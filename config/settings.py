"""Django settings for convocacao_processes project."""

import os
import sys
from datetime import timedelta
from pathlib import Path

from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

DJANGO_ENVIRONMENT = os.environ.get("DJANGO_ENVIRONMENT", "local")
MS_PATH = os.environ.get("MS_PATH", "/ms-importa-arquivos")
AMBIENTE_APLICACAO = os.environ.get("AMBIENTE_APLICACAO", DJANGO_ENVIRONMENT)

BASE_DIR = Path(__file__).resolve().parent.parent
# Adiciona a pasta 'apps' ao sys.path do Python
sys.path.insert(0, os.path.join(BASE_DIR, "apps"))

SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"
ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "qa-api-sigla.sme.prefeitura.sp.gov.br",
    "hom-api-sigla.sme.prefeitura.sp.gov.br",
]
CSRF_TRUSTED_ORIGINS = [
    "https://qa-api-sigla.sme.prefeitura.sp.gov.br",
    "https://hom-api-sigla.sme.prefeitura.sp.gov.br",
]

# Application definition
INSTALLED_APPS = [
    "elasticapm.contrib.django",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "django_filters",
    "auditlog",
    "drf_spectacular",
    "core",
    "importa_arquivos",
    "exporta_arquivo",
]

MIDDLEWARE = [
    "elasticapm.contrib.django.middleware.TracingMiddleware",
    "sigla_sdk.middlewares.CorrelationIdMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "sigla_sdk.middlewares.AuditlogJWTMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
DB_ENGINE = os.environ.get("DB_ENGINE", "django.db.backends.postgresql")

if DB_ENGINE == "django.db.backends.sqlite3":
    DATABASES = {
        "default": {
            "ENGINE": DB_ENGINE,
            "NAME": os.environ.get("DB_NAME", BASE_DIR / "db.sqlite3"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": DB_ENGINE,
            "NAME": os.environ.get("DB_NAME", "db_sigla"),
            "USER": os.environ.get("DB_USER", "postgres"),
            "PASSWORD": os.environ["DB_PASSWORD"],
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"  # noqa: E501
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation.MinimumLengthValidator"  # noqa: E501
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation.CommonPasswordValidator"  # noqa: E501
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation.NumericPasswordValidator"  # noqa: E501
        ),
    },
]


# Internationalization
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")

_ms_path_segment = (MS_PATH or "/ms-importa-arquivos").strip("/")
if DJANGO_ENVIRONMENT != "local":
    STATIC_URL = f"/{_ms_path_segment}/django_static/"
    MEDIA_URL = f"/{_ms_path_segment}/media/"
else:
    STATIC_URL = "/django_static/"
    MEDIA_URL = "/media/"

MEDIA_ROOT = os.path.join(BASE_DIR, "media")

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CORS settings
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = True
CORS_EXPOSE_HEADERS = ["Content-Disposition"]

DESCRICAO_API = """
API do microsserviço de **importação e exportação de arquivos** do SIGLA
(SME-SP). Recebe os arquivos de habilitados, vagas e lotes, busca as
escolhas na PRODAM e repassa os dados aos microsserviços de candidatos e de
escolhas. No sentido inverso, gera os arquivos de vagas, candidatos e lotes
enviados ao SIGPEC.

## Autenticação

Envie o token **JWT** emitido pelo microsserviço de usuários no header
`Authorization: Bearer <token>`. Também são aceitos HTTP Basic e a sessão
do Django Admin. As rotas atendem chamadas sem credencial, mas uma
credencial **inválida** é recusada com **403**: o serviço não responde 401.

## Arquivos

Os uploads usam `multipart/form-data`, com o arquivo no campo `arquivo`.
As respostas que são arquivo vêm em `text/plain` ou `text/csv`, com o nome
no header `Content-Disposition`.

## Erros

- **400** com `{"<campo>": ["..."]}`: dados ou filtros inválidos.
- **400** com `{"detail": "...", "detalhes": "..."}`: arquivo recusado ou
  falha ao enviar os dados a outro serviço, nas importações de habilitados,
  vagas e escolhas. `detalhes` nem sempre vem.
- **400**, **404** ou **502** com `{"mensagem": "...", "detail": "..."}`:
  arquivo de lotes recusado ou falha ao gerar uma exportação.
- **403** com `{"detail": "...", "code": "..."}`: credencial recusada.
- **404** com `{"detail": "..."}`: registro ou página não encontrados.
- **422** com um arquivo de texto: exportação de lote em que há candidatos
  sem escolha.
- **500**: erro inesperado. Só a importação de escolhas e as exportações de
  vagas e de candidatos devolvem corpo JSON nesse caso.

## Paginação

A listagem de importações de habilitados retorna um array simples. As de
layouts e de cabeçalhos usam `page`, com 10 itens por página, e respondem
com `count`, `next`, `previous` e `results`. As demais usam `page` e
`page_size` (padrão 10) e respondem com `links`, `count`, `page`,
`page_size` e `results`.
"""

SPECTACULAR_SETTINGS = {
    "TITLE": "Importa Arquivo Sigla API",
    "DESCRIPTION": DESCRICAO_API,
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "TAGS": [
        {
            "name": "Importação de habilitados",
            "description": (
                "Upload do CSV de candidatos habilitados de um concurso, "
                "enviado ao MS-Candidatos."
            ),
        },
        {
            "name": "Importação de vagas",
            "description": (
                "Upload do CSV de vagas por unidade escolar, enviado ao "
                "MS-Escolhas."
            ),
        },
        {
            "name": "Importação de escolhas",
            "description": (
                "Busca do resultado de convocação na PRODAM e envio das "
                "escolhas ao MS-Escolhas."
            ),
        },
        {
            "name": "Importação de lotes",
            "description": (
                "Upload do TXT de lotes do SIGPEC, que atualiza os "
                "habilitados no MS-Candidatos."
            ),
        },
        {
            "name": "Layouts de importação",
            "description": (
                "Colunas esperadas nos arquivos de habilitados e de vagas."
            ),
        },
        {
            "name": "Exportação de vagas SIGPEC",
            "description": (
                "Arquivo de vagas de um processo e cargo no formato do "
                "SIGPEC."
            ),
        },
        {
            "name": "Exportação de vagas por processo",
            "description": (
                "Arquivo de vagas de um processo e cargo, por unidade "
                "escolar."
            ),
        },
        {
            "name": "Exportação de candidatos por processo",
            "description": (
                "Arquivo com os dados cadastrais dos habilitados de um "
                "processo e cargo."
            ),
        },
        {
            "name": "Exportação de lotes",
            "description": (
                "Arquivo de um lote com a escolha de cada candidato, para "
                "o SIGPEC."
            ),
        },
        {
            "name": "Cabeçalho da exportação de lotes",
            "description": (
                "Cadastro das linhas de cabeçalho do arquivo de lote. Hoje "
                "a exportação grava um cabeçalho fixo e não consulta este "
                "cadastro."
            ),
        },
    ],
    "ENUM_NAME_OVERRIDES": {
        "StatusImportacaoEnum": (
            "importa_arquivos.models.constants."
            "CHOICES_STATUS_IMPORTACAO_ARQUIVO"
        ),
        "TipoImportacaoEnum": (
            "importa_arquivos.models.constants."
            "CHOICES_TIPO_IMPORTACAO_ARQUIVO"
        ),
        "ModoImportacaoEscolhasEnum": (
            "importa_arquivos.models.constants."
            "CHOICES_MODO_IMPORTACAO_ESCOLHAS"
        ),
        "StatusExportacaoEnum": (
            "exporta_arquivo.models.exportacao_lote.StatusExportacao"
        ),
    },
    "APPEND_COMPONENTS": {
        "securitySchemes": {
            "jwtAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": (
                    "Token JWT emitido pelo microsserviço de usuários do "
                    "SIGLA, enviado em `Authorization: Bearer <token>`."
                ),
            },
        }
    },
}

# DRF settings
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": (
        "rest_framework.pagination.PageNumberPagination"
    ),
    "PAGE_SIZE": 10,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "sigla_sdk.autenticacao.authentication.ApiKeyAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# AuditLog settings
AUDITLOG_INCLUDE_ALL_MODELS = False

# Logging
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "sigla_sdk.logging.json_formatter.CustomJsonFormatter",
            "format": (
                "%(levelname)s %(asctime)s %(module)s %(filename)s %(lineno)d %(funcName)s %(message)s"  # noqa: E501
            ),
        },
    },
    "handlers": {
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
        "elasticapm": {
            "level": "DEBUG",
            "class": "elasticapm.contrib.django.handlers.LoggingHandler",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console", "elasticapm"],
            "level": "INFO",
            "propagate": False,
        },
        "importa_arquivos": {
            "handlers": ["console", "elasticapm"],
            "level": "DEBUG",
            "propagate": False,
        },
        "exporta_arquivo": {
            "handlers": ["console", "elasticapm"],
            "level": "DEBUG",
            "propagate": False,
        },
        "django.server": {
            "handlers": ["console", "elasticapm"],
            "level": "ERROR",
            "propagate": False,
        },
        "elasticapm.errors": {
            "level": "ERROR",
            "handlers": ["console"],
            "propagate": False,
        },
        "elasticapm.logging": {
            "level": "INFO",
            "handlers": ["console"],
            "propagate": False,
        },
    },
}

ELASTIC_APM = {
    "SERVICE_NAME": os.environ.get(
        "ELASTIC_APM_SERVICE_NAME", "SME-SIGLA-MS-Importacao-Arquivos"
    ),
    "SECRET_TOKEN": os.environ.get("ELASTIC_APM_SECRET_TOKEN", ""),
    "SERVER_URL": os.environ.get(
        "ELASTIC_APM_SERVER_URL", "http://localhost:8200"
    ),
    "SERVER_TIMEOUT": os.environ.get("ELASTIC_APM_SERVER_TIMEOUT", "35s"),
    "ENVIRONMENT": os.environ.get(
        "ELASTIC_APM_ENVIRONMENT", AMBIENTE_APLICACAO
    ),
    "ENABLED": os.environ.get("ELASTIC_APM_ENABLED", "0") == "1",
    "CAPTURE_BODY": os.environ.get("ELASTIC_APM_CAPTURE_BODY", "off"),
    "CAPTURE_HEADERS": os.environ.get("ELASTIC_APM_CAPTURE_HEADERS", "0")
    == "1",
    "SANITIZE_FIELD_NAMES": [
        "password",
        "passwd",
        "secret",
        "token",
        "api_key",
        "apikey",
        "authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
        "cpf",
        "email",
        "telefone",
        "celular",
        "rg",
        "endereco",
        "cep",
        "data_nascimento",
    ],
    "TRANSACTION_SAMPLE_RATE": float(
        os.environ.get("ELASTIC_APM_TRANSACTION_SAMPLE_RATE", "0.3")
    ),
    "METRICS_INTERVAL": os.environ.get("ELASTIC_APM_METRICS_INTERVAL", "10s"),
    "FLUSH_INTERVAL": os.environ.get("ELASTIC_APM_FLUSH_INTERVAL", "10s"),
    "MAX_BATCH_EVENT_COUNT": int(
        os.environ.get("ELASTIC_APM_MAX_BATCH_EVENT_COUNT", "1000")
    ),
    "MAX_QUEUE_EVENT_COUNT": int(
        os.environ.get("ELASTIC_APM_MAX_QUEUE_EVENT_COUNT", "1000")
    ),
    "TRANSACTION_MAX_SPANS": int(
        os.environ.get("ELASTIC_APM_TRANSACTION_MAX_SPANS", "500")
    ),
    "DJANGO_TRANSACTION_NAME_FROM_ROUTE": True,
    "LOG_LEVEL": os.environ.get("ELASTIC_APM_LOG_LEVEL", "INFO"),
    "LOG_ECS_REFORMATTING": os.environ.get(
        "ELASTIC_APM_LOG_ECS_REFORMATTING", "off"
    ),
    "RECORDING": True,
    "TRANSACTIONS_ROOT_UNNAMED": True,
    "CAPTURE_ERRORS": True,
    "CAPTURE_PERFORMANCE": True,
    "CAPTURE_TRANSACTIONS": True,
    "CAPTURE_SPANS": True,
    "CAPTURE_TRANSACTION_STACKTRACES": True,
    "CAPTURE_TRANSACTION_STACKTRACES_LIMIT": 10,
}


# SERVICES

CANDIDATOS_API_URL = os.environ.get(
    "CANDIDATOS_API_URL", "http://localhost:8000"
)
CANDIDATOS_API_TIMEOUT = int(os.environ.get("CANDIDATOS_API_TIMEOUT", 30))
CANDIDATOS_API_KEY = os.environ.get("CANDIDATOS_API_KEY", "")

CONCURSOS_API_URL = os.environ.get(
    "CONCURSOS_API_URL", "http://localhost:8001"
)
CONCURSOS_API_TIMEOUT = int(os.environ.get("CONCURSOS_API_TIMEOUT", 30))
CONCURSOS_API_KEY = os.environ.get("CONCURSOS_API_KEY", "")

ESCOLHA_API_URL = os.environ.get("ESCOLHA_API_URL", "http://localhost:8004")
ESCOLHA_API_TIMEOUT = int(os.environ.get("ESCOLHA_API_TIMEOUT", 30))
ESCOLHA_API_KEY = os.environ.get("ESCOLHA_API_KEY", "")

PROCESSOS_CONVOCACAO_API_URL = os.environ.get(
    "PROCESSOS_CONVOCACAO_API_URL", "http://localhost:8000"
)
PROCESSOS_CONVOCACAO_API_KEY = os.environ.get(
    "PROCESSOS_CONVOCACAO_API_KEY", ""
)
PROCESSOS_CONVOCACAO_API_TIMEOUT = int(
    os.environ.get("PROCESSOS_CONVOCACAO_API_TIMEOUT", 30)
)

AGENDAS_API_URL = os.environ.get("AGENDAS_API_URL", "http://localhost:8007")
AGENDAS_API_KEY = os.environ.get("AGENDAS_API_KEY", "")
AGENDAS_API_TIMEOUT = int(os.environ.get("AGENDAS_API_TIMEOUT", 30))

# API Key (autenticação entre microsserviços)
API_KEY = os.environ.get("API_KEY", "")
API_KEY_HEADER = os.environ.get("API_KEY_HEADER", "X-API-Key")

JWT_SIGNING_KEY = os.environ.get("JWT_SIGNING_KEY", SECRET_KEY)

SIMPLE_JWT = {
    "SIGNING_KEY": JWT_SIGNING_KEY,
    "ALGORITHM": "HS256",
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=1440),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# PRODAM API Configuration
PRODAM_ESCOLHAS_API_URL = os.environ.get("PRODAM_ESCOLHAS_API_URL")
PRODAM_API_TOKEN = os.environ.get("PRODAM_API_TOKEN")
PRODAM_API_USUARIO = os.environ.get("PRODAM_API_USUARIO")
PRODAM_API_SENHA = os.environ.get("PRODAM_API_SENHA")

# Celery (broker, result backend e beat)
_celery_redis_url = os.environ.get("CELERY_REDIS_URL", "").strip()
CELERY_BROKER_URL = _celery_redis_url
CELERY_RESULT_BACKEND = _celery_redis_url
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = True
# A consulta PRODAM usa timeout de 300s; o limite da task precisa ser maior.
CELERY_TASK_SOFT_TIME_LIMIT = int(
    os.environ.get("CELERY_TASK_SOFT_TIME_LIMIT", 300)
)
CELERY_TASK_TIME_LIMIT = int(os.environ.get("CELERY_TASK_TIME_LIMIT", 360))
# Fila dedicada no Redis compartilhado (outros MS usam a fila "celery")
CELERY_TASK_DEFAULT_QUEUE = "importa_arquivos"

CELERY_BEAT_SCHEDULE = {
    "enfileirar-importacao-escolhas": {
        "task": "importa_arquivos.tasks.enfileirar_importacoes_escolhas",
        # 1x ao dia às 08:00 (America/Sao_Paulo via CELERY_TIMEZONE)
        "schedule": crontab(hour=8, minute=0),
    },
}
