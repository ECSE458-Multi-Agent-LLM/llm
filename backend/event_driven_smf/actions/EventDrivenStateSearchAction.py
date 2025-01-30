
from resources.SMFAction import SMFAction
from resources.n_shot_examples_event_driven import get_n_shot_examples
from resources.util import call_llm, extract_event_driven_states_table

class EventDrivenStateSearchAction(SMFAction):
    """
    The EventDrivenStateSearchAction uses the description of a system to find
    all states in the UML state machine of the system

    Input(s): description of the system, name of the system
    Output(s): An HTML table with a column "State Name", containing the names of all the states in the UML State Machine of the system
    """

    name: str = "event_driven_state_search_action"
    args: dict = {}
    usage: str = "Given a description of a system, identify all states in the UML state machine of the system"
    description: str = ""
    log_file_path: str = ""

    def execute(self):
        """
        The execute function prompts the LLM to find all states in the UML state machine from the textual
        description of the system
        """

        self.log(f"Running {self.name}...")

        system_name = self.belief.get("event_driven_system_name_search_action")
        n_shot_example_list = self.belief.get("n_shot_examples")

        prompt = f"""
                You are an expert requirements engineer specializing in designing UML state machines from textual descriptions of systems. Your task is to identify all states of a UML state machine based on the given system description.

                Here is the system description:
                <system_description>
                {self.description}
                </system_description>

                Here is the system name:
                <system_name>
                {system_name}
                </system_name>

                Please follow these instructions carefully:

                1. Read the system name and description thoroughly.
                2. Identify all states mentioned or implied in the system description.
                3. Create an HTML table listing all the identified states.
                4. Output the table wrapped in <states_table> tags.

                Before providing your final answer, wrap your thought process in <state_analysis> tags. In this analysis:
                1. List all explicit states mentioned in the description.
                2. Consider and list any implied states based on the system's behavior.
                3. Review and consolidate the list, removing duplicates or combining similar states.
                This will help ensure a thorough analysis of the system description.

                The output format for the states table should be as follows:

                <states_table>
                ```html
                <table border="1">
                <tr><th>StateName</th></tr>
                <tr><td>State1</td></tr>
                <tr><td>State2</td></tr>
                <tr><td>State3</td></tr>
                </table>
                ```
                </states_table>

                {get_n_shot_examples(n_shot_example_list,['system_name','system_description', 'states_table'])}

                It is extremely important to check the problem description for any continuous event that occurs repeatedly, as these events should be represented in separate states. 
                While you may think these events should merely be transitions, we need to capture the fact that these events are occuring repeatedly in the table. 
                In the end, we will take into account parallel regions such that these independent states/events don't interfere with other states.
                If you find any such event, you must include 1 or more rows for each in transitions_events_table. 
                Such events must not interfere with other states at all.
                At the most basic level, this continous event will be a state on it's own, with transitions being from and to the same state.
                At a more advanced level, this would be represented in multiple new states, independent of any other state used for other purposes.
                If there is such event, and the table does not include the appropriate rows, your response will be rejected.
                Don't worry about the system being in 1 state at a time. Assume that the system can be in multiple states at a time.

                It is also extremely important that states do not behave like actions. States should not do things, they should be doing or being things. For example, don't use "Stop at X" as an example, but rather "At X"
                
                Sometimes you may come across events that are dependent on eachother. 
                For example, let's say you have event X and Y, except that event Y can only take place after event X. 
                In this case, consider making them actual states in addition to keeping the events. 
                They could potentially be treated separately from the the other states, as a parallel region.
                For example, if you have state A with event XY, you can have state A, X, Y, in addition to event XY.

                Don't get too caught up with what the focus of the state machine is. We can focus on multiple aspects of the system in parallel.
                Also, be as granular as you can. If you can think of an event affecting potential states, then include them, even if they seem irrelvant to the focus of the system.
                
                Also if in an event does something to component, include the IF AND ONLY IF the component's states are included. For example, if you have an event where something is happening to something else like "Open Window", then it is of utmost importance that the "Window"'s states are included as states "Window Open", "Window Closed" and not only in events "Open Window". If this rule is not respected, your answer will be rejected. You have to respect this rule even if you don't think they add anything to the state machine, or are irrelant.

                Sometimes you may find a state XY, but the model could reflect the system more accurately if they were to be split into state X and Y. To identify these, consider if state X and Y would have the same transitions. If yes, then keep XY, otherwise split them.
                Keep in mind, sometimes you have a certain state A. And then an event that basically keeps the system in state A for longer. In such cases, do not create a new state A_extended. Keep state A, and add a transition that goes back to itself.
    
                Remember to keep your answer concise and focused on the required output. Accuracy is crucial; an incorrect answer could result in serious consequences for the project and your professional reputation.

                As you work on this task, imagine the satisfaction of creating a precise and valuable UML state machine that will greatly benefit the development team and end-users. Your expertise in this area is highly valued, and your contribution will make a significant impact on the project's success.
                """

        self.log(prompt)
        response = call_llm(prompt=prompt, temperature=0.7)

        event_driven_states_table = extract_event_driven_states_table(llm_response=response)

        self.log(event_driven_states_table)

        return event_driven_states_table
