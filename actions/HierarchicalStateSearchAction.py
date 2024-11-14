from sherpa_ai.actions.base import BaseAction
from util import call_gpt4, call_claude, extract_hierarchical_state_table, extract_transitions_guards_actions_table
from n_shot_examples import get_n_shot_examples

class HierarchicalStateSearchAction(BaseAction):
    name: str = "hierarchical_state_search_action"
    args: dict = {}
    usage: str = "Identify all hierarchical states in the system"
    description: str = ""

    def execute(self):
        print(f"Running {self.name}...")

        modeled_system, _ = self.belief.get('state_event_search_action')
        transitions_table = self.belief.get('action_search_action')
        prompt = f'''You are an AI assistant specialized in analyzing and optimizing state machines and state diagrams. You will be provided with a table that lists transitions between states, including the originating state, destination state, triggering event, associated action, and any guard conditions.

        Determine Parent States:
        Given a state transition table with states and their transitions, identify parent (hierarchical) states that encapsulate the logic of the original states. Produce an optimized state machine by removing redundancies.

        Instructions:

            1.	Analyze the Input Transition Table:
                Examine the transitions to identify states that can be logically grouped based on similar transitions or behaviors.
                Look for guard conditions that apply to multiple transitions; this can help in determining parent states.
            2.	Determine Parent States:
                Identify states that encapsulate or logically group other states based on their transitions.
                Parent states should manage how their child states transition to other states and encapsulate common behaviors.
            3.	Remove Redundancies:
                After identifying parent states, eliminate any redundant transitions, guard conditions, actions, states, and events that are no longer necessary.
                Ensure that the optimized state machine maintains the same overall behavior as the original.
            4.	Produce the Optimized State Machine:
                Update the transition table to reflect the introduction of parent states and the removal of redundancies.
                Ensure consistency and correctness in the transitions and states.
                In the end you need to output 2 html tables with the following format:
        
        {get_n_shot_examples(["Printer", "Spa Manager"], ["system_description", "transitions_events_guards_table", "hierarchical_state_table", "transitions_events_guards_table"])}

        Example:

        The system description: {self.description}

        The system you are modeling: {modeled_system}

        The transitions table: {transitions_table}

        Parent state table:

        Updated transitions table: 
        '''
        answer = call_claude(prompt)
        hierarchical_state_table = extract_hierarchical_state_table(answer)
        updated_transitions_table = extract_transitions_guards_actions_table(answer)
        return hierarchical_state_table, updated_transitions_table
