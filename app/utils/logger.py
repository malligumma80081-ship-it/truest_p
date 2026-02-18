import sys
from loguru import logger

def setup_logging():
    # Remove default handler
    logger.remove()
    
    # Add standardized console handler
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
    )
    
    # Add file handler for errors
    logger.add(
        "logs/error.log",
        rotation="10 MB",
        retention="10 days",
        level="ERROR",
        compression="zip"
    )

    # Add file handler for all activity
    logger.add(
        "logs/access.log",
        rotation="100 MB",
        retention="30 days",
        level="INFO",
    )

    return logger
