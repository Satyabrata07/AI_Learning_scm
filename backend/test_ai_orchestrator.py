
from database import SessionLocal
from services.ai.providers.nvidia_provider import NVIDIAProvider
from services.ai.ai_orchestrator import AIOrchestrator


def main():

    db = SessionLocal()

    try:
        print("\n========== SUPPLYIQ AI ORCHESTRATOR TEST ==========")

        provider = NVIDIAProvider()
        orchestrator = AIOrchestrator()

        messages = [
            {
                "role": "system",
                "content": (
                    "You are SupplyIQ, an expert supply chain "
                    "management assistant. Use business tools "
                    "to retrieve actual data. Analyse the results "
                    "accurately and explain your findings."
                )
            },
            {
                "role": "user",
                "content": (
                    "Analyse supplier SUP-0001. Explain its "
                    "purchase order activity, shipment performance "
                    "and any important observations."
                )
            }
        ]

        print("\nProvider:", provider.__class__.__name__)
        print("Tool calling:", provider.supports_tool_calling)

        print("\nSending question to AI Orchestrator...")

        answer = orchestrator.run(
            provider=provider,
            db=db,
            messages=messages
        )

        print("\n========== FINAL AI ANSWER ==========")
        print(answer)

        print("\n========== TEST COMPLETED ==========")

    except Exception as error:
        print("\nTEST FAILED:")
        print(type(error).__name__, str(error))
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
