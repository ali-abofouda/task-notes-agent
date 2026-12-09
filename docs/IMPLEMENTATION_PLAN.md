# Task & Notes Organizer Agent — خطة البناء والتوثيق المعماري

> **الهدف:** بناء وكيل إنتاجي لإدارة المهام والملاحظات اليومية يجمع بين:
> 1. **ذاكرة دائمة (`Persistent Memory`)** عبر `SqliteSaver` و`thread_id` بحيث يتذكر سياق الجلسات حتى بعد إغلاق التطبيق.
> 2. **أدوات `CRUD` حتمية (`SQLite`)** لإضافة وتحديث وإغلاق والبحث في المهام والملاحظات.
> 3. **بث متدفق حي (`Token-by-Token + Step Streaming`)** عبر `astream_events(..., version="v2")` مع فلترة `langgraph_node`.

---

## 1. المشكلة الهندسية التي يحلها المشروع

المساعدون التقليديون عديمو الحالة (`Stateless`) يفشلون في إدارة المهام المتتابعة لأنهم ينسون ما أضفته قبل ثوانٍ:
- المستخدم: *"أضف مهمة مراجعة ملف الـ PR"* $\leftarrow$ الوكيل ينشئ المهمة رقم `#4`.
- المستخدم: *"ارفع أولويتها إلى عالية"* $\leftarrow$ بدون ذاكرة لا يعرف الوكيل أن *"أولويتها"* تعود للمهمة `#4`.
- المستخدم: *"لخّص مهامي المفتوحة اليوم"* $\leftarrow$ بدون `Streaming` ينتظر المستخدم عدة ثوانٍ أمام شاشة فارغة بدل رؤية التلخيص كلمة بكلمة.

---

## 2. المعمارية (`LangGraph Stateful ReAct + Streaming`)

```mermaid
flowchart LR
    START((START)) --> AGENT["agent (LLM + System Prompt)"]
    AGENT -->|tools_condition: tool_calls| TOOLS["ToolNode (Tasks & Notes CRUD)"]
    AGENT -->|tools_condition: final reply| END((END))
    TOOLS -->|Observe tool result| AGENT

    AGENT -.->|Save state at every Super Step| CKPT[("SqliteSaver (checkpoints.db)")]
    TOOLS -.->|Persist tasks & notes| DB[("SQLite (workspace.db)")]
```

### آلية البث المتدفق (`Streaming Pipeline`)
- **`on_tool_start` / `on_tool_end`:** لعرض حالة التنفيذ للعميل فوراً (مثل: *"جارٍ حفظ المهمة..."*).
- **`on_chat_model_stream` مع فلترة `metadata["langgraph_node"] == "agent"`:** لبث الرد النهائي توكن بتوكن (`Token-by-Token`) دون تسريب أي مخرجات وسيطة.

---

## 3. تصميم قاعدة البيانات (`workspace.db`)

| الجدول | الأعمدة الأساسية |
| :--- | :--- |
| **`tasks`** | `id (PK)`, `title`, `priority (low/medium/high)`, `status (open/done)`, `due_date`, `created_at` |
| **`notes`** | `id (PK)`, `title`, `content`, `tags`, `created_at` |

*(بينما تُحفظ لقطات المحادثة `Checkpoints` في `data/checkpoints.db` عبر `SqliteSaver` مع عزل كل جلسة بـ `thread_id`).*

---

## 4. الأدوات المخططة (`agent/utils/tools.py`)

1. `add_task(title, priority="medium", due_date=None)` — إضافة مهمة جديدة وإرجاع `task_id`.
2. `update_task(task_id, status=None, priority=None)` — تحديث حالة أو أولوية مهمة.
3. `list_tasks(status="open", priority=None)` — استعراض المهام المفلترة.
4. `add_note(title, content, tags="")` — حفظ ملاحظة جديدة.
5. `search_notes(keyword)` — البحث في الملاحظات بالعنوان أو المحتوى أو الوسوم.

---

## 5. خطة التنفيذ خطوة بخطوة

1. **الخطوة 1 (مكتملة جزئياً):** تهيئة `README.md`، `docs/IMPLEMENTATION_PLAN.md`، ونواة `agent/graph.py`.
2. **الخطوة 2 — الإعدادات والنماذج (`config.py`, `state.py`, `schemas.py`):** إعداد `Pydantic BaseSettings` وعقود مدخلات الأدوات.
3. **الخطوة 3 — قاعدة البيانات والأدوات (`db.py`, `tools.py`, `nodes.py`):** تنفيذ عمليات `SQLite` وربطها بالـ `@tool` والـ `System Prompt`.
4. **الخطوة 4 — واجهة البث (`apps/cli.py` + `apps/streamlit_app.py`):** دعم `astream_events(version="v2")` لبث التوكنز حيّاً + التبديل بين جلسات `thread_id` محفوظة.
5. **الخطوة 5 — الاختبارات والرفع (`tests/` + `GitHub`):** تغطية `CRUD` والذاكرة الدائمة بـ `pytest` ورفع المستودع إلى `GitHub`.
