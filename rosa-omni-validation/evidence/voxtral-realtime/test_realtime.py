import asyncio
import base64
import json
import sys
import wave
from pathlib import Path

import websockets

BASE = Path(__file__).resolve().parent
URL = "ws://127.0.0.1:18020/v1/realtime"
MODEL = "voxtral-realtime-4b"

async def run():
    with wave.open(str(BASE / "input.wav"), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getframerate() == 16000
        assert wav.getsampwidth() == 2
        audio = wav.readframes(wav.getnframes())

    transcript = []
    completed = False
    events = []

    async with websockets.connect(
        URL,
        open_timeout=20,
        max_size=16 * 1024 * 1024
    ) as ws:

        async def receive():
            message = json.loads(await asyncio.wait_for(ws.recv(), 120))
            events.append(message)
            print("EVENT:", message.get("type"))
            return message

        first = await receive()
        if first.get("type") != "session.created":
            raise RuntimeError(f"Unexpected handshake: {first}")

        await ws.send(json.dumps({
            "type": "session.update",
            "model": MODEL
        }))

        await ws.send(json.dumps({
            "type": "input_audio_buffer.commit"
        }))

        for offset in range(0, len(audio), 4096):
            chunk = audio[offset:offset + 4096]
            await ws.send(json.dumps({
                "type": "input_audio_buffer.append",
                "audio": base64.b64encode(chunk).decode("ascii")
            }))

        await ws.send(json.dumps({
            "type": "input_audio_buffer.commit",
            "final": True
        }))

        print(f"Sent {len(audio):,} PCM bytes. Receiving transcription...")

        while True:
            event = await receive()
            kind = event.get("type")

            if kind == "transcription.delta":
                delta = event.get("delta", "")
                transcript.append(delta)
                print("DELTA:", repr(delta))

            elif kind == "transcription.done":
                final_text = event.get("text", "".join(transcript))
                (BASE / "transcription.txt").write_text(final_text + "\n")
                print("\nFINAL TRANSCRIPTION:", final_text)
                completed = True
                break

            elif kind == "error":
                print("SERVER ERROR:", json.dumps(event, indent=2))
                break

    (BASE / "events.json").write_text(
        json.dumps(events, indent=2) + "\n"
    )

    if not completed:
        raise RuntimeError("No transcription.done event received")

    print("\nREALTIME_ENDPOINT_VALIDATED")

if __name__ == "__main__":
    try:
        asyncio.run(run())
    except Exception as exc:
        print(f"TEST FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
