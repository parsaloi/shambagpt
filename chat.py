def start_terminal_chat():
    print("--- ShambaAdvisor v1 (Maize Specialist) ---")
    print("Uliza swali kuhusu upandaji wa mahindi (Type 'exit' to quit)")
    
    while True:
        user_input = input("\nFarmer: ")
        if user_input.lower() in ["exit", "quit"]:
            break
        
        # Simulating the background task processing
        print("Bot is thinking...") 
        response = agent_executor.invoke({"input": user_input})
        
        # WhatsApp style formatting [Borrowed from video]
        print(f"\nAdvisor: *MAIZE ADVISORY*\n{response['output']}")

if __name__ == "__main__":
    start_terminal_chat()