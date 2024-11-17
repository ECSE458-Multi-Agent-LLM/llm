def name_prompt(description):
    prompt = f"""
        You are an AI assistant specialized in designing UML state machines from a textual description of a system. Given the description of the system, your task is to identify the name of the system for which you are creating the UML state machine.

        The textual description of the system is the following:
        <description>
        {description}
        </description>
        
        You MUST output the name of the system in the following format:
        <system>  
        System: "Generic System Name"
        </system>

        """
    return prompt
