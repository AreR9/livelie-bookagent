import os


# abre el archivo .env saca las claves secretas que estan ahi y las guarda en la compu sin usar librerias extra
def load_dotenv():
	"""Load values from a project .env file without an external dependency."""
	env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
	try:
		with open(env_path, encoding="utf-8") as env_file:
			for line in env_file:
				line = line.strip()
				if not line or line.startswith("#"):
					continue
				if line.startswith("export "):
					line = line[7:].lstrip()
				key, separator, value = line.partition("=")
				if separator:
					value = value.strip().strip("\"'")
					os.environ.setdefault(key.strip(), value)
	except FileNotFoundError:
		pass


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TEXT_MODEL = os.getenv("GROQ_MODEL_NAME", "openai/gpt-oss-120b")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GOOGLE_KEY = os.getenv("GOOGLE_BOOKS_API_KEY")
DB_PATH = os.getenv("DB_PATH", "libreria.db")