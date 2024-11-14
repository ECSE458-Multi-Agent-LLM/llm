import os
import openai
import re
import anthropic
from bs4 import BeautifulSoup, Tag
from n_shot_examples import get_n_shot_examples


openai.api_key = os.environ.get("OPENAI_API_KEY")
client = anthropic.Anthropic()

def call_gpt4(prompt, model="gpt-4o", max_tokens=1200, temperature=0.7):
    response = openai.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens
    )

    return response.choices[0].message.content


def call_claude(prompt, model="claude-3-5-sonnet-20241022", max_tokens=120, temperature=0.7):
    response = client.messages.create(
    model=model,
    max_tokens=max_tokens,
    temperature=temperature,
    messages=[{"role": "user", "content": prompt}],
    )

    print(response.usage) # Get the usage statistics for the API call for how many input and output tokens were used.


    return response.content[0].text

def extract_html_tables(llm_response : str) -> list[Tag]:
    # extract the content within the ```html code blocks using regex
    code_blocks = re.findall(r'```html(.*?)```', llm_response, re.DOTALL)
    
    tables = []
    
    # for each HTML code block, parse and extract the tables
    for block in code_blocks:
        # parse the HTML content
        soup = BeautifulSoup(block, 'html.parser')
        
        # find all <table> elements from parsed elements
        table_elements = soup.find_all('table')
        
        # extract each table's HTML and add to list of tables
        for table in table_elements:
            tables.append(table)
    
    return tables

def extract_table_using_headers(llm_response: str, headers : list[str]) -> Tag:
    
    # find all tables in the response
    tables = extract_html_tables(llm_response=llm_response)
    
    for table in tables:
        current_table_headers = [th.get_text().strip() for th in table.find_all('th')]
        
        if all(header in current_table_headers for header in headers):
            return table
    
    return None

def extract_states_events_table(llm_response):
    states_events_table_headers = ["Current State", "Event", "Next State(s)"]
    states_events_table = extract_table_using_headers(llm_response=llm_response,
                                                      headers=states_events_table_headers)
    return states_events_table

def extract_parallel_states_table(llm_response):
    parallel_states_table_headers = ["Parallel State", "Substate"]
    parallel_states_table = extract_table_using_headers(llm_response=llm_response,
                                                        headers=parallel_states_table_headers)
    return parallel_states_table

def extract_transitions_guards_table(llm_response : str, includeHeader : bool) -> Tag:
    transitions_guards_table_headers = ["From State", "To State", "Event", "Guard"]
    transitions_guards_table = extract_table_using_headers(llm_response=llm_response,
                                                           headers=transitions_guards_table_headers)
    if not includeHeader and transitions_guards_table:
        first_row = transitions_guards_table.find('th')
        if first_row:
            first_row.decompose()
    return transitions_guards_table

def extract_history_state_table(llm_response : str, includeHeader: bool) -> Tag:
    history_table_headers = ["From State", "Event", "Guard", "Action"]
    history_table = extract_table_using_headers(llm_response=llm_response,
                                                           headers=history_table_headers)
    if not includeHeader and history_table:
        first_row = history_table.find('th')
        if first_row:
            first_row.decompose()
    return history_table

def extract_hierarchical_state_table(llm_response : str) -> Tag:
    history_table_headers = ["Superstate", "Substate"]
    history_table = extract_table_using_headers(llm_response=llm_response,
                                                headers=history_table_headers)
    return history_table

def appendTables(table1 : Tag, table2 : Tag) -> Tag:
    for row in table2.find_all('tr'):
        table1.append(row)
    return table1

def addColumn(table : Tag, headerName : str, columnIdx : int, placeholderValue : str):
    soup = BeautifulSoup(str(table), 'html.parser')

    # Add a new header for the new column
    if headerName:
        new_header = soup.new_tag('th')
        new_header.string = headerName
        header_row = table.find('tr')
        header_row.insert(columnIdx, new_header)

    # Add new column data to each row
    for row in table.find_all('tr')[1 if headerName else 0:]:  # Skip the header row
        new_col = soup.new_tag('td')
        new_col.string = placeholderValue
        row.insert(columnIdx, new_col)

    return table

def extractColumn(table : Tag, columnIdx : int):
    column_list = []
    # soup = BeautifulSoup(str(table), 'html.parser')

    # # Find the table
    # table = soup.find('table', {'id': 'myTable'})

    # Add new column data to each row
    if table:
        for row in table.find_all('tr')[1:]:  # Skip the header row=
            cols = row.find_all('td')
            column_list.append(cols[columnIdx].get_text())

    return column_list

def extract_transitions_guards_actions_table(llm_response : str) -> Tag:
    transitions_guards_table_events_headers = ["From State", "To State", "Event", "Guard", "Action"]
    transitions_guards_actions_table = extract_table_using_headers(llm_response=llm_response,
                                                                   headers=transitions_guards_table_events_headers)
    return transitions_guards_actions_table
    
def gsm_tables_to_dict(hierarchical_states_table : Tag, transitions_table : Tag, parallel_state_table : Tag):
    states = []
    transitions = []
    parallel_regions = []

    # Add states to state list
    states += list(set(extractColumn(hierarchical_states_table, 0) + extractColumn(hierarchical_states_table, 1) + extractColumn(transitions_table, 0) + extractColumn(transitions_table, 1) + extractColumn(parallel_state_table, 1)))

    for row in transitions_table.find_all('tr')[1:]:  # Skip the header row=
        cols = row.find_all('td')
        transition = {
            "trigger": cols[2].get_text(),
            "source": cols[0].get_text(),
            "dest": cols[1].get_text(),
        }
        if (cols[4].get_text() != "NONE"):
            transition["before"] = cols[4].get_text()
        if (cols[3].get_text() != "NONE"):
            transition["conditions"] = cols[3].get_text()
        
        transitions.append(transition)
    
    if hierarchical_states_table:
        for row in hierarchical_states_table.find_all('tr')[1:]:  # Skip the header row=
            cols = row.find_all('td')

            try:
                stateIdx = states.index(cols[0].get_text())
            except ValueError:
                stateIdx = [states.index(dic) for dic in states if isinstance(dic, dict) and dic['name'] == cols[0].get_text()][0]

            if not isinstance(states[stateIdx], dict):
                hierarchical_state = {
                    "name": cols[0].get_text(),
                    "children": [cols[1].get_text()]
                }
                states[stateIdx] = hierarchical_state
            else:
                states[stateIdx]['children'].append(cols[1].get_text())
    
    if parallel_state_table:
        for row in parallel_state_table.find_all('tr')[1:]:  # Skip the header row=
            cols = row.find_all('td')

            region = [parallel_regions.index(dic) for dic in parallel_regions if isinstance(dic, dict) and dic['name'] == cols[0].get_text()]

            if not region:
                region = {
                    "name": cols[0].get_text(),
                    "regionChildren": [cols[1].get_text()]
                }
                parallel_regions[region[0]] = region
            else:
                parallel_regions[region[0]]['regionChildren'].append(cols[1].get_text())

    # Remove all spaces not to confuse mermaid
    states = list(map(state_remove_spaces, states))
    transitions = list(map(transitions_remove_spaces, transitions))
    parallel_regions = list(map(regions_remove_spaces, parallel_regions))

    return states, transitions, parallel_regions

def state_remove_spaces(state):
    if isinstance(state, dict):
        state['name'] = state['name'].replace(' ', '')
        state['children'] = [s.replace(' ', '') for s in state['children']]
    else:
        state = state.replace(' ', '')
    return state

def transitions_remove_spaces(transition):
    transition['source'] = transition['source'].replace(' ', '')
    transition['dest'] = transition['dest'].replace(' ', '')
    return transition

def regions_remove_spaces(region):
    region['name'] = region['name'].replace(' ', '')
    region['regionChildren'] = [s.replace(' ', '') for s in region['regionChildren']]
    return region

if __name__ == "__main__":
    prompt = f""" Given the problem description, identify what the states and events are and make sure not to include any redundant states or events by making sure that you parse the output for any states or events that might be redundant. Ensure that the states are defined specifically in the context of the object being modeled. It’s important to note that a complete state machine has an initial state and that states might have multiple events occurring on them resulting in multiple transitions from the current state to other states. 
            
            Output the name of the system in the following format:  
            System: "System Name" 
            
            Then produce the HTML table that summarizes the states and events MUST use these table headers:
            ```html <table border="1"> <tr> <th>Current State</th> <th>Event</th> <th>Next State(s)</th> </tr> </table> ```

            {get_n_shot_examples(["Printer", "Spa Manager"], ["system_description", "transitions_events_table"])}
            
            Example:
            
            System: 

            Problem Description:                           
            The Thermomix® TM6 is an all-in-one kitchen appliance that preps ingredients and cooks them to perfection.
            On delivery, the Thermomix® TM6 is set to transportation mode. When the selector (button) is pressed to start up the Thermomix® TM6 for the first time, the transportation mode is automatically deactivated, and the home screen is shown. To turn the Thermomix® TM6 off, hold the selector down for at least five seconds until a message appears to confirm that the Thermomix® TM6 is switching off. You can then release the selector. If the Thermomix® TM6 has been turned off, pressing the selector turns it back on and the home screen is shown. To save energy, the Thermomix® TM6 switches off automatically after 15 minutes when not in use. A message appears for the last 30 seconds, allowing automatic shutdown to be canceled and the home screen to be shown (by selecting cancel on the appliance’s screen or by removing the cooking bowl).
            To cook a meal, select a recipe on the screen and then select start to follow the step-by-step instructions. First, add ingredients as instructed. The integrated scale weighs them and allows the next step only if the correct amount has been added. Continue to the next step by selecting next on the screen. The Thermomix® TM6 chops the ingredients for as long as and at the speed required for the recipe. When the chopping step is done, select next for the Thermomix® TM6 to start the cooking step. Again, the Thermomix® TM6 cooks the meal at the temperature and time required for the recipe. At the end of any recipe step, the Thermomix® TM6 may prompt you to add further ingredients, which are then again weighed, chopped, and cooked. After the last step, the Thermomix® TM6 informs you that the meal is ready to be served. When the cooking bowl is removed, the Thermomix® TM6 returns to the home screen. It is not possible to cook a meal if the cooking bowl is not correctly placed on the Thermomix® TM6.
            The selector button raises the following events: selectorPressed (the selector is pressed and released immediately), selectorHeld (the selector is pressed and not released immediately), and selectorReleased (the selector is released after being held).

            Output:
        """
    print(call_claude(prompt))
