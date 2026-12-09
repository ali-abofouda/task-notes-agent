# توثيق مشروع TaskFlow AI (`Task & Notes Organizer Agent`)

دليل هندسي ومعماري شامل يشرح تصميم الوكيل، الذاكرة الدائمة عبر `SqliteSaver`، البث الحي للتوكنز، والواجهات.

## فهرس الوثائق

| الملف | المحتوى |
| :--- | :--- |
| [01-architecture.md](./01-architecture.md) | المعمارية الكاملة، قاعدة البيانات (`workspace.db`)، وفصل `prompts.py` و`schemas.py` |
| [02-memory-and-streaming.md](./02-memory-and-streaming.md) | آلية الذاكرة الدائمة (`SqliteSaver` / `AsyncSqliteSaver`) وبث `astream_events v2` |
| [03-setup-testing-and-ui.md](./03-setup-testing-and-ui.md) | إعدادات `Pydantic`، واجهات `CLI` و`Streamlit`، واختبارات `pytest` |
