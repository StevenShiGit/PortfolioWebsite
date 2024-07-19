import logging

# Configure the logger
logger = logging.getLogger('flask_logger')  # 'flask_logger' is an arbitrary name
logger.setLevel(logging.DEBUG) # DEBUG includes all levels of logs (DEBUG, INFO, WARNING, ERROR, CRITICAL)

# Create handlers
file_handler = logging.FileHandler('app.log') # FileHandler logs to file
console_handler = logging.StreamHandler() # StreamHandler logs to console

# Create formatters and add them to handlers
formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)
