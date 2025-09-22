
from pathlib import Path

import logging

# Create logs directory
Path("logs").mkdir(exist_ok=True)

# Configure basic logging for the tutorial
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
            logging.FileHandler('logs/a2atutorial.log'),
            logging.StreamHandler()
        ]
)
logger = logging.getLogger("A2A_Tutorial_Notebook") # Create a logger specific to this tutorial
logger.info("A2A SDK and libraries imported. Logging configured.")



# Standard paths for agent cards (as per A2A specification)
PUBLIC_AGENT_CARD_PATH = "/.well-known/agent.json"
EXTENDED_AGENT_CARD_PATH = "/agent/authenticatedExtendedCard" # If we use extended cards




def get_logger(name: str) -> logging.Logger:
    """Utility function to get a logger with the specified name."""
    return logging.getLogger(name)
