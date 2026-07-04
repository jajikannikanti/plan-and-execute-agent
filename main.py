from graph import app

if __name__ == "__main__":
    goal = "research the current state of open-source LLM training frameworks, compare three of them, and write a technical summary"
    result = app.invoke({"goal": goal})
    print(result["final_report"])