"""Integer RGB timeline sampler; mirrors the portable firmware renderer."""
from .model import LED_COUNT


def sample(animation, elapsed_ms, brightness=255):
    tick = max(0, int(elapsed_ms)) // 10
    duration = animation["duration_ms"] // 10
    tick = tick % duration if animation["loop"] else min(tick, duration)
    pixels = [(0, 0, 0)] * LED_COUNT
    for zone in animation["zones"]:
        frames = zone["keyframes"]
        left = frames[0]
        colour = left["rgb"]
        for right in frames[1:]:
            if tick < right["time_ms"] // 10:
                if left["transition"] == "linear":
                    distance = (right["time_ms"] - left["time_ms"]) // 10
                    weight = tick - left["time_ms"] // 10
                    colour = [(a*(distance-weight) + b*weight + distance//2)//distance
                              for a, b in zip(left["rgb"], right["rgb"])]
                break
            left, colour = right, right["rgb"]
        output = tuple((channel*brightness + 127)//255 for channel in colour)
        for key in zone["keys"]:
            pixels[key] = output
    return pixels
