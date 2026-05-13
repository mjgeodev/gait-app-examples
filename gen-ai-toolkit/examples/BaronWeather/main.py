from dotenv import load_dotenv

from baronweather import BaronWeatherNode, Last
from gait import Flow

if __name__ == "__main__":
    load_dotenv()

    (head := BaronWeatherNode()) >> Last();

    flow = Flow(head)

    # Execute the flow :-)
    flow(prompt="What is the weather conditions of 601 Travis St #1400, Houston, TX");
    print(flow.scratchpad.content)
