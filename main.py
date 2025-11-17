"""
Main entry point for the CloserAI application.
"""
import asyncio
from loguru import logger

from src.workflow import OutreachWorkflow
from src.config import settings


async def main():
    """Main function to run the outreach workflow."""
    
    # Configure logging
    logger.add(
        "logs/closerAi_{time}.log",
        rotation="1 day",
        retention="7 days",
        level=settings.log_level
    )
    
    logger.info("Starting CloserAI - Personalized Outreach System")
    
    # Example input data
    input_data = {
        "target_name": "John Doe",
        "target_company": "TechCorp Inc.",
        "target_linkedin_url": "https://www.linkedin.com/in/johndoe",
        "target_website": "https://www.techcorp.com",
        "product_docs_query": "automation tools for sales teams"
    }
    
    # Initialize and run workflow
    workflow = OutreachWorkflow()
    result = await workflow.run(input_data)
    
    # Display results
    if result.get("error"):
        logger.error(f"Workflow failed: {result['error']}")
    else:
        logger.info("=" * 80)
        logger.info("FINAL EMAIL")
        logger.info("=" * 80)
        logger.info(f"Subject: {result['final_subject']}")
        logger.info("")
        logger.info(result['final_email'])
        logger.info("=" * 80)
        logger.info(f"Personalization Score: {result['personalization_score']}")
        logger.info("=" * 80)
        
        # Print to console
        print("\n" + "=" * 80)
        print("GENERATED EMAIL")
        print("=" * 80)
        print(f"To: {input_data['target_name']} ({input_data['target_company']})")
        print(f"Subject: {result['final_subject']}")
        print("\n" + result['final_email'])
        print("\n" + "=" * 80)
        print(f"Personalization Score: {result['personalization_score']:.2f}")
        print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
