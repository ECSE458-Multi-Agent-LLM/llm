import re
from sherpa_ai.actions.base import BaseAction
from util import call_gpt4
import re
import json
from prompts import name_prompt
from datetime import datetime

class EventDrivenSystemNameSearchAction(BaseAction):
    name: str = "event_driven_system_name_search_action"
    args: dict = {}
    usage: str = "Given a textual description of a system, identify the name of the system"
    description: str = ""

    def execute(self):
        print(f"Running {self.name}...")
        prompt = name_prompt(description=self.description)
        response = call_gpt4(prompt=prompt,
                             temperature=0.7)

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # Save responses in file
        with open('output/EventDrivenSystemNameResponse.txt', "a+") as file: 
            file.write(f"Run @ {timestamp}:\n - {response}\n")

            
    
        system_name = re.search(r"System:\s*\"(.*?)\"", response)
        if system_name:
            result_json = json.dumps({"system_name": system_name.group(1)}, indent=4)
            with open('output/EventDrivenSystemName.json', "w") as file: 
                file.write(result_json)
        else:
            raise BaseException("400 Bad Request: System name not found")
        
        


        return system_name