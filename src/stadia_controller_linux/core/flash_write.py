"""Erases the target partition and writes the firmware image.

Erases in 16 KiB steps like Google's tool, which keeps each command short
enough to finish inside the USB timeout and gives a smooth progress bar.
"""

ERASE_STEP = 16 * 1024


def erase(session, start: int, length: int, progress=lambda fraction: None) -> None:
    done = 0
    while done < length:
        step = min(ERASE_STEP, length - done)
        session.erase(start + done, step)
        done += step
        progress(done / length)


def write(session, start: int, image: bytes, progress=lambda fraction: None) -> None:
    session.write(start, image, progress)
