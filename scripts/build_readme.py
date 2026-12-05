"""Writes README.md (EN) and README.ru.md (RU) from one template.

    py -3.13 scripts/build_readme.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/jutaru-dev/jutaru-dev"
RAW = "https://raw.githubusercontent.com/jutaru-dev/jutaru-dev/output"


H32 = 'height="32"'


def pic(name: str, alt: str, attrs: str = 'width="100%"') -> str:
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: light)" srcset="assets/{name}-light.svg" />\n'
        f'  <img src="assets/{name}-dark.svg" {attrs} alt="{alt}" />\n'
        "</picture>"
    )


TEXT = {
    "en": {
        "switch": (
            f'{pic("lang-en-on", "English", H32)}\n'
            f'<a href="{REPO}/blob/main/README.ru.md">{pic("lang-ru-off", "Русский", H32)}</a>'
        ),
        "banner_alt": "Jutaru — fullstack developer",
        "titles": {"about": "About", "projects": "Projects", "stack": "Stack", "activity": "Activity", "contact": "Contact"},
        "about": (
            "I'm **Tamerlan**, online — **Jutaru**. A fullstack developer from Kazakhstan: I own the whole product, "
            "from the interface and API to the database, Docker and deploy.\n\n"
            "I build dev tools I'd want myself; the first one is out, more are on the way."
        ),
        "code": """const jutaru = {
  role: "fullstack developer",
  location: "Kazakhstan, UTC+5",
  focus: ["product UI", "APIs", "databases", "infra & deploy"],
  now: "building dev tools, starting with envsonar",
  motto: "ship it, then make it beautiful",
};""",
        "stack_alt": [
            "Frontend: HTML, CSS, TypeScript, JavaScript, React, Next.js, Vue, Nuxt, Tailwind, Vite",
            "Backend: .NET, C#, C++, Laravel, PHP, Python, FastAPI, Node.js, Express",
            "Data and infra: PostgreSQL, MySQL, SQLite, Prisma, Supabase, Firebase, Docker, GitHub Actions, Git",
        ],
        "snake_alt": "Contribution graph eaten by a snake",
        "envsonar_alt": "envsonar: finds env vars your code reads but .env.example forgot",
        "footer_alt": "Jutaru, built in Kazakhstan",
    },
    "ru": {
        "switch": (
            f'<a href="https://github.com/jutaru-dev">{pic("lang-en-off", "English", H32)}</a>\n'
            f'{pic("lang-ru-on", "Русский", H32)}'
        ),
        "banner_alt": "Jutaru — fullstack-разработчик",
        "titles": {"about": "Обо мне", "projects": "Проекты", "stack": "Стек", "activity": "Активность", "contact": "Связь"},
        "about": (
            "Я **Тамерлан**, в сети — **Jutaru**. Fullstack-разработчик из Казахстана: отвечаю за продукт целиком — "
            "от интерфейса и API до базы данных, Docker и деплоя.\n\n"
            "Делаю инструменты для разработчиков, которыми пользовался бы сам; первый уже вышел, следующие на подходе."
        ),
        "code": """const jutaru = {
  role: "fullstack-разработчик",
  location: "Казахстан, UTC+5",
  focus: ["продуктовый UI", "API", "базы данных", "инфраструктура и деплой"],
  now: "делаю dev-инструменты, первый — envsonar",
  motto: "сначала выпусти, потом сделай красиво",
};""",
        "stack_alt": [
            "Фронтенд: HTML, CSS, TypeScript, JavaScript, React, Next.js, Vue, Nuxt, Tailwind, Vite",
            "Бэкенд: .NET, C#, C++, Laravel, PHP, Python, FastAPI, Node.js, Express",
            "Данные и инфраструктура: PostgreSQL, MySQL, SQLite, Prisma, Supabase, Firebase, Docker, GitHub Actions, Git",
        ],
        "snake_alt": "Змейка съедает граф контрибуций",
        "envsonar_alt": "envsonar: находит переменные, которые код читает, а .env.example забыл",
        "footer_alt": "Jutaru, сделано в Казахстане",
    },
}

ICONS = [
    "html,css,ts,js,react,nextjs,vue,nuxtjs,tailwind,vite",
    "dotnet,cs,cpp,laravel,php,py,fastapi,nodejs,express",
    "postgres,mysql,sqlite,prisma,supabase,firebase,docker,githubactions,git",
]


def readme(lang: str) -> str:
    t = TEXT[lang]
    ti = t["titles"]
    stack = "<br/>\n".join(
        "  <picture>"
        f'<source media="(prefers-color-scheme: light)" srcset="https://skillicons.dev/icons?i={icons.replace(',', '%2C')}&theme=light" />'
        f'<img src="https://skillicons.dev/icons?i={icons}&theme=dark" height="44" alt="{alt}" /></picture>'
        for icons, alt in zip(ICONS, t["stack_alt"])
    )
    return f"""<p align="center">
{t["switch"]}
</p>

<p align="center">
{pic(f"banner-{lang}", t["banner_alt"])}
</p>

{pic(f"section-about-{lang}", ti["about"])}

{t["about"]}

```ts
{t["code"]}
```

{pic(f"section-projects-{lang}", ti["projects"])}

<p>
  <a href="https://github.com/jutaru-dev/envsonar">{pic(f"project-envsonar-{lang}", t["envsonar_alt"])}</a>
</p>

{pic(f"section-stack-{lang}", ti["stack"])}

<p>
{stack}
</p>

{pic(f"section-activity-{lang}", ti["activity"])}

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{RAW}/snake-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{RAW}/snake-light.svg" />
  <img alt="{t["snake_alt"]}" src="{RAW}/snake-dark.svg" width="100%" />
</picture>

{pic(f"section-contact-{lang}", ti["contact"])}

<p>
  <a href="https://t.me/TamerlanZR">{pic("btn-telegram", "Telegram", 'height="48"')}</a>
  <a href="mailto:zanshugurov07@gmail.com">{pic("btn-email", "Email", 'height="48"')}</a>
</p>

<p align="center">
{pic(f"footer-{lang}", t["footer_alt"])}
</p>
"""


for lang, name in (("en", "README.md"), ("ru", "README.ru.md")):
    (ROOT / name).write_text(readme(lang), encoding="utf-8")
print("ok")
