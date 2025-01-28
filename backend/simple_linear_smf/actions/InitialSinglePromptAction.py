

import os
import re
import subprocess
from resources.SMFAction import SMFAction
from resources.n_shot_examples_single_prompt import get_n_shot_examples
from resources.util import call_llm


class InitialSinglePromptAction(SMFAction):
  """
  The InitialSinglePromptAction prompts the LLM with a single prompt 
  as used in single_prompt.py. This provides a starting point for the
  simple linear SMF and allows subsequents prompts to use a progressive-hint
  prompting strategy
  """

  name: str = "initial_single_prompt_action"
  args: dict = {} # provided from the LLM
  usage: str = "Create a base UML state machine for the provided system description. Allows for the LLM to build off of a rough draft solution"
  description: str = ""
  log_file_path: str = ""


  def execute(self):

    self.log(f"Running {self.name}...")

    prompt = f'''You are an AI assistant specialized in generating state machines using Umple syntax. Based on the problem description provided, your task is to:

                1.	Derive implicit knowledge from each sentence
                2.	Explain how you parse the problem description to extract states for state machine
                3.	Explain how you parse the problem description to extract transitions for the state machine
                4.	Explain how you parse the problem description to extract hierarchical states for the state machine
                5.	Explain how you parse the problem description to extract concurrent regions for the state machine
                6.	Explain how you parse the problem description to extract history states for the state machine
                7.	Assemble the state machine in umple code using information from steps 1. through 6. and encapsulate the code between brackets like the following: <umple_code_solution>code</umple_code_solution>

              Use Umple documentation as a guide and ensure the state machines generated comply with Umple syntax standards. Additionally, ensure that there are no warnings or errors generated from the Umple code you provide.

              The following are examples.

              {get_n_shot_examples(self.belief.get("n_shot_examples"), ["system_description", "umple_code_solution"])}

              Now your Problem Description: 
              {self.belief.get("description")}

              Provide your answer:

              '''
    
    print(prompt)

    for i in range(5):
        answer = call_llm(prompt)
        
        generated_umple_code_search = re.search(r"<umple_code_solution>(.*?)</umple_code_solution>", answer, re.DOTALL)

        if generated_umple_code_search:
            generated_umple_code = generated_umple_code_search.group(1)
        else:
            error = f"Attempt {i} at extracting umple code failed\n\n"
            with open(self.log_file_path, 'a') as file:
                self.log(error)
            continue
        
        self.log(f"Attempt {i} at extracting umple code successful\nGenerated umple code:")
        self.log(generated_umple_code)
        break

    # return the string containing the generated umple code
    return generated_umple_code