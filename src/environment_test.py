
from environment.bizhawk import BizHawkEnvironment

env = BizHawkEnvironment()

try:
    observation, info = env.step(
        buttons=["Right", "B"],
        frames=4
    )

    print("Observation size:", observation.size)
    print("Emulator frame:", info["frame"])
    print("Sequence:", info["sequence"])

    observation.show()

finally:
    env.close()
