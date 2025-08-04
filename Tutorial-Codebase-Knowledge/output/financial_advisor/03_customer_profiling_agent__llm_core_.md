# Chapter 3: Customer Profiling Agent (LLM Core)

Welcome back! In [Chapter 1: User Interface & Initial Profiling](01_user_interface___initial_profiling.md), we built the "front door" where users introduce themselves. Then, in [Chapter 2: Risk Aversion Estimator](02_risk_aversion_estimator.md), we added a specialist tool to get a more objective measure of the user's risk tolerance.

So far, our application has gathered some facts, but it hasn't really *talked* to the user yet. It's like having a form and a risk assessment score, but no actual advisor to discuss goals and preferences with. How do we make our application understand a user's goals like "I want to save for a house" or preferences like "I only want to invest in green energy"?

This is where the **Customer Profiling Agent** comes in – it's the conversational "brain" of our financial advisor!

## What's the Big Idea? The Conversational Brain

Imagine sitting down with a real financial advisor after filling out their initial forms. You wouldn't just hand them the paper and get a plan back instantly. You'd have a conversation! You'd explain your goals ("I want to retire comfortably in 20 years"), they might ask clarifying questions ("How much do you plan to save each month?"), and you'd discuss your preferences ("I'm interested in ethical investments").

Our Customer Profiling Agent acts like this conversational advisor. It uses a powerful **Large Language Model (LLM)** – think of models like ChatGPT – to understand natural language, manage the flow of the conversation, figure out the user's detailed goals, confirm their specific investment preferences, and even use special tools to perform calculations.

**Use Case:** After submitting the initial form, the user starts chatting with the advisor: "Okay, I see my risk score. Now, I want to start saving for my child's university fund. They start in 10 years, and I think it will cost around $100,000. I can probably save $500 a month." The Customer Profiling Agent needs to understand this goal, check if it seems achievable based on the details, and guide the conversation forward.

## Key Ingredients

Building this conversational brain involves a few key components:

1.  **FastAPI Service:** Just like our Risk Estimator, the Agent runs as its own specialized microservice using FastAPI. This allows other parts of our system (like the User Interface, eventually) to "talk" to the agent by sending web requests.
2.  **Azure OpenAI (The LLM):** This is the core language understanding engine. We use Microsoft Azure's version of powerful OpenAI models (like `gpt-4o-mini`). It's what allows the agent to understand the user's text messages and generate human-like responses.
3.  **LangChain:** Think of LangChain as the conductor of an orchestra. The LLM is a powerful instrument, but LangChain helps us connect it with other pieces:
    *   **Prompts:** Templates that tell the LLM *how* to behave (e.g., "You are a helpful financial advisor...").
    *   **Tools:** Special functions the LLM can decide to use (like a calculator).
    *   **Memory/State:** A way to remember the conversation history.
    *   **Routers/Chains:** Ways to structure the conversation flow and decision-making.
4.  **Chat State (`chat_history`):** A simple Python dictionary that acts as the agent's short-term memory. It keeps track of things like:
    *   Has the introduction happened? (`introduction_state`)
    *   Has the user defined a clear goal? (`profiling_state`)
    *   Has the user confirmed their preferences? (`preferences_state`)
    *   The actual back-and-forth text (`history`)
    *   Key data like the estimated `risk_aversion` and the corresponding suggested investment `allocation`.
5.  **Router (`router/main.py`):** A small module that uses the LLM to quickly analyze the user's latest message and decide *what kind* of message it is (a goal, a preference, or something else?). This helps direct the message to the right handler.
6.  **Handlers (`smart/`, `preferences/`, `fallback/`):** Specialized modules, each designed to handle a specific type of user input:
    *   **SMART Goal Analysis (`smart/`):** Checks if a user's financial goal is Specific, Measurable, Achievable, Relevant, and Time-bound. It can use tools to perform calculations.
    *   **Preference Confirmation (`preferences/`):** Understands and extracts user preferences (e.g., "invest in tech", "avoid fossil fuels").
    *   **Fallback (`fallback/`):** Handles messages that don't fit the other categories, gently guiding the user back to defining goals or preferences.
7.  **Tools (`smart/tools.py`):** Functions the agent can call to get specific information or perform calculations. For example, a tool to calculate the future value of an investment.

## How It Works: A Conversation Flow

Let's trace how the agent handles a user message after the initial setup.

1.  **Initialization (One time):** When the system knows the user's risk score (from Chapter 2), it calls an `/initialize` endpoint on the agent. This sets the initial `risk_aversion` in the `chat_history` and determines a starting investment `allocation` and expected `annual_return`.

    ```python
    # Simplified from services/customer_profiling/app.py
    chat_history = { # The agent's memory
        "introduction_state": False, # Has the intro happened?
        "profiling_state": False, # Has a valid goal been set?
        "preferences_state": False, # Have preferences been confirmed?
        "history": "chat history...", # Stores the conversation text
        "risk_aversion": 2, # Default, updated by /initialize
        "annual_return": 0.05, # Default, updated by /initialize
        "allocation": None # Default, updated by /initialize
    }

    @router.post("/initialize")
    async def initialize_chat(data: dict):
        chat_history["introduction_state"] = True
        risk_aversion = data['risk_aversion_estimate'][0] # Get score from Chapter 2
        chat_history['risk_aversion'] = risk_aversion
        # --- Logic to set annual_return and allocation based on risk_aversion ---
        # Example: If risk_aversion is low (e.g., <= 1)
        # chat_history['annual_return'] = 0.08
        # chat_history['allocation'] = {"Stocks": 0.8, ...}
        # (Code includes logic for different risk levels)
        # ---
        print(f"Chat initialized with risk aversion: {risk_aversion}")
        return {"message": "Introduction state updated"}
    ```
    *   This code sets up the `chat_history` and defines an `/initialize` function. When called with the risk score, it updates the history with the score and a suggested investment mix.

2.  **User Sends Message:** The user types a message (e.g., "I want to save $50k for a house down payment in 5 years") and sends it to the agent's main `/router` endpoint.

3.  **Routing:** The `/router` endpoint receives the message. It calls the `decide_route` function.

    ```python
    # Simplified from services/customer_profiling/app.py
    @router.post("/router")
    async def route_request(initial_state: dict): # initial_state contains user's 'query'

        # 1. Ask the router module where to send the query
        endpoint = decide_route(initial_state) # Calls the LLM router

        # 2. Based on the router's decision, call the correct handler
        if endpoint == "check_smart":
            # If already profiled, maybe it's a fallback situation
            if chat_history['profiling_state']:
                 response = await send_fallback(initial_state, chat_history)
            else: # Otherwise, analyze the goal
                 response = await check_smart(initial_state, chat_history)
            chat_history["history"] += response.get('answer', '') # Update history

        elif endpoint == "preferences_confirmation":
            response = await confirm_preferences(initial_state, chat_history)
            chat_history["history"] += response.get('answer', '') # Update history

        # 3. If no clear goal is set yet, treat as fallback
        elif not chat_history['profiling_state']:
            response = await send_fallback(initial_state, chat_history)

        # ... other potential routing logic ...

        return response # Send the handler's response back to the user
    ```
    *   This function gets the user's message (`initial_state['query']`).
    *   It calls `decide_route` to figure out the message type.
    *   It then calls the appropriate handler function (`check_smart`, `confirm_preferences`, or `send_fallback`).
    *   It updates the `chat_history` with the response.

4.  **Router Logic (`router/main.py`):** The `decide_route` function uses the LLM with a specific prompt to classify the user's query.

    ```python
    # Simplified from services/customer_profiling/router/main.py
    from langchain_openai import AzureChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate
    from pydantic import BaseModel, Field # For structured output

    # Define the expected output structure
    class Router(BaseModel):
        endpoint: str = Field(description="One of: check_smart, fallback, preferences_confirmation")

    def decide_route(query_data: dict):
        llm = AzureChatOpenAI(azure_deployment="gpt-4o-mini", ...) # Initialize LLM
        structured_llm = llm.with_structured_output(Router) # Tell LLM to use our structure

        router_template = """
        Route the query to "check_smart" if it describes a financial goal (amount, time).
        Route to "preferences_confirmation" if it describes investment preferences (ethical, specific industries).
        Route to "fallback" otherwise.
        ## EXAMPLES:
        "I want to buy a house worth 500k in 10 years" -> "check_smart"
        "I only want ethical investments" -> "preferences_confirmation"
        "What's the weather like?" -> "fallback"
        """
        route_prompt = ChatPromptTemplate.from_messages([
            ("system", router_template),
            ("human", "The investor query: {query}")
        ])
        router_chain = route_prompt | structured_llm
        response = router_chain.invoke({"query": query_data['query']})
        print(f"Router decided: {response.endpoint}")
        return response.endpoint
    ```
    *   This uses LangChain (`ChatPromptTemplate`, `with_structured_output`) to guide the LLM.
    *   The prompt gives clear instructions and examples.
    *   The LLM reads the user's query and the prompt, then outputs which endpoint (`check_smart`, `preferences_confirmation`, `fallback`) is the best match, fitting it into the `Router` structure.

5.  **Handler Execution (Example: `check_smart`):** If the router decided "check_smart", the `check_smart` function (defined in `app.py` which calls logic from `smart/main.py`) is executed. This part might involve:
    *   Using the LLM to extract details (goal, amount, time).
    *   Using a **Tool** like `check_achievable` to calculate if the goal is realistic given the initial investment, contributions, time, and expected return (from `chat_history`).
    *   Updating the `profiling_state` in `chat_history` if the goal is valid.
    *   Generating a response (e.g., "Okay, saving $50k in 5 years looks achievable with your current plan. Next, let's talk about your investment preferences..." or "Hmm, saving $50k in only 2 years might be tough. Could we adjust the timeline or savings amount?").

    ```python
    # Simplified Tool definition from services/customer_profiling/smart/tools.py
    from langchain_core.tools import tool

    @tool # Decorator tells LangChain this is a callable tool
    def check_achievable(initial_investment: float, monthly_contribution: float,
                         annual_return: float, target_value: float, time_horizon: int):
        """Calculates future value and checks if target is met."""
        # ... (calculation logic as shown in Chapter 2 context) ...
        r = annual_return / 12
        t = time_horizon * 12
        FV = initial_investment * (1 + r)**t + monthly_contribution * ((1+r)**t - 1) / r
        if FV >= target_value:
            return f"Achievable: True, Future Value: {FV:.2f}"
        else:
            return f"Achievable: False, Future Value: {FV:.2f}"

    # Simplified agent logic sketch (conceptual)
    # Inside the 'smart' handler logic (triggered by check_smart call)
    # 1. Use LLM to extract parameters (initial_investment, monthly_contribution, etc.) from user query.
    # 2. Get annual_return from chat_history.
    # 3. Call the check_achievable tool with these parameters.
    # 4. Get the result string (e.g., "Achievable: True, Future Value: 51000.00").
    # 5. Use LLM again to formulate a nice response to the user based on the tool's result.
    # 6. Update chat_history['profiling_state'] = True if achievable.
    ```
    *   The `check_achievable` function is marked with `@tool` so LangChain knows the LLM can call it.
    *   The `smart` handler orchestrates extracting information, calling the tool, and generating a user-friendly response.

6.  **Response:** The response generated by the chosen handler is sent back to the user. The `chat_history` is updated, ready for the next message.

## Under the Hood: The Agent's Thought Process

Let's visualize the flow when a user sends a message about a goal:

```mermaid
sequenceDiagram
    participant U as User
    participant CPA as Customer Profiling Agent (FastAPI)
    participant R as Router (LLM)
    participant SGA as Smart Goal Agent (Handler)
    participant CT as Calculation Tool

    U->>CPA: POST /router (Sends query: "Save $50k in 5 years")
    CPA->>R: decide_route(query)
    R->>CPA: Returns "check_smart"
    CPA->>SGA: check_smart(query, chat_history)
    SGA->>SGA: Use LLM to extract goal details (50k, 5 years)
    SGA->>CT: check_achievable(initial=0, monthly=..., return=0.05, target=50k, time=5)
    Note over CT: Uses data from query & chat_history
    CT->>SGA: Returns "Achievable: True, FV: 51234.56"
    SGA->>SGA: Use LLM to craft response based on tool result
    SGA->>CPA: Returns response ("Great, that goal looks achievable...")
    CPA->>CPA: Update chat_history (history, profiling_state=True)
    CPA->>U: Sends final response
```

This diagram shows:
1.  The User sends a message to the main Agent service (CPA).
2.  The Agent asks the Router (R) where to send it.
3.  The Router classifies it as a goal ("check_smart").
4.  The Agent calls the Smart Goal Agent handler (SGA).
5.  SGA analyzes the goal, potentially calling the Calculation Tool (CT).
6.  SGA formulates a response and sends it back via the main Agent service.
7.  The Agent updates its memory (`chat_history`) and sends the response to the User.

The other handlers (`preferences_confirmation`, `fallback`) work similarly, but with different internal logic and prompts tailored to their specific tasks (extracting preferences or guiding the user).

## Conclusion

You've now met the "brain" of our financial advisor – the **Customer Profiling Agent (LLM Core)**. This powerful component acts as the conversational partner for the user.

We learned that:
*   It runs as a **FastAPI** service.
*   It uses an **LLM (Azure OpenAI)** for language understanding and generation.
*   **LangChain** orchestrates the LLM, prompts, tools, and memory.
*   It maintains **Chat State** (`chat_history`) to remember the conversation.
*   A **Router** directs user messages to the appropriate **Handler** (Goal Analysis, Preferences, Fallback).
*   Handlers can use **Tools** (like calculators) to perform specific tasks.
*   It manages the flow from understanding goals to confirming preferences.

This agent transforms our application from a simple data collector into something that can intelligently interact with the user, understand their needs in detail, and prepare the ground for creating a personalized financial plan.

But where does the *data* for that plan come from? An advisor needs up-to-date information about markets, stocks, bonds, etc. How do we gather that? That's the job of our next component.

**Next:** [Chapter 4: Data Collection Service](04_data_collection_service.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)