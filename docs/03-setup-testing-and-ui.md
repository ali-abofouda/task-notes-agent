# الإعدادات، الواجهات، والاختبارات (`Config, UI & Testing`)

## 1. الإعدادات ([config.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/agent/utils/config.py))
- يستخدم `Settings(BaseSettings)` لقراءة `.env`، وحماية المفاتيح بـ `SecretStr`، والتحقق من `default_recursion_limit` (بين `4` و`100`).
- يفعّل `LangSmith` عند ضبط `LANGSMITH_TRACING=true`، ويهيئ `ChatGroq` (`openai/gpt-oss-120b`) أو `ChatGoogleGenerativeAI` كـ `Fallback`.

---

## 2. واجهات التشغيل (`apps/`)

### أ. واجهة سطر الأوامر غير المتزامنة ([cli.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/apps/cli.py))
- سؤال واحد على خيط محدد: `python apps/cli.py --thread work-session --query "..."`
- وضع تفاعلي مستمر: `python apps/cli.py --thread work-session`

### ب. واجهة الويب ([streamlit_app.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/apps/streamlit_app.py))
- تصميم SaaS داكن (`Obsidian + Indigo/Violet`) في [.streamlit/config.toml](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/.streamlit/config.toml) مع إخفاء قوائم `Streamlit` الافتراضية.
- **شريط تنقل علوي (`Navbar`) + قسم `Hero Section`** يوضح المزايا المعمارية الثلاث.
- **شاشة مقسومة (`Split Workspace`):**
  - **اليسار (`Command Center`):** أزرار إجراءات سريعة، محادثة محفوظة عبر `SqliteSaver`، وبث حي توكن بتوكن.
  - **اليمين (`Live Board`):** عرض فوري للمهام بشارات الأولوية (`HIGH / MEDIUM / LOW`) والبحث في الملاحظات.

---

## 3. الاختبارات (`tests/` — `5/5` اختبارات ناجحة)

| الملف | عدد الاختبارات | ماذا يختبر؟ |
| :--- | :---: | :--- |
| `tests/test_db.py` | `3` | دورة `CRUD` للمهام، خطأ المهمة غير الموجودة، وإنشاء/بحث الملاحظات |
| `tests/test_tools_and_memory.py` | `2` | تكامل الأدوات الخمس + استمرارية `SqliteSaver` بعد إعادة فتح القاعدة من القرص |

لتشغيل الاختبارات:
```powershell
pytest -v
```
