# المعمارية وقاعدة البيانات (`Architecture & Storage`)

## 1. المشكلة الهندسية
تحتاج إدارة المهام والملاحظات اليومية إلى تفاعل متعدد الجولات يعتمد على السياق السابق (مثل: *"أضف مهمة..."* ثم *"ارفع أولويتها إلى عالية"* دون تكرار اسم المهمة أو رقمها)، مع حفظ البيانات فعلياً وبث الإجابات فورياً دون انتظار.

---

## 2. مخطط المعمارية (`Stateful ReAct + Persistent Storage`)

```mermaid
flowchart LR
    START((START)) --> AGENT["agent (prompts.py + LLM)"]
    AGENT -->|tools_condition: tool_calls| TOOLS["ToolNode (5 CRUD Tools)"]
    AGENT -->|tools_condition: final reply| END((END))
    TOOLS -->|Observe tool result| AGENT

    AGENT -.->|Save state per Super Step| CKPT[("checkpoints.db (SqliteSaver)")]
    TOOLS -.->|Read / Write tasks & notes| DB[("workspace.db (SQLite)")]
```

---

## 3. تصميم قاعدة البيانات والأدوات

### أ. جداول `data/workspace.db` في [db.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/agent/utils/db.py)
- **`tasks`:** `id (PK)`, `title`, `priority ('low' | 'medium' | 'high')`, `status ('open' | 'done')`, `due_date`, `created_at`.
- **`notes`:** `id (PK)`, `title`, `content`, `tags`, `created_at`.

### ب. الأدوات الخمس وعقود `Pydantic` في [schemas.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/agent/utils/schemas.py) و[tools.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/agent/utils/tools.py)
- `add_task(title, priority, due_date)` — إضافة مهمة وإرجاع السجل متضمناً `id`.
- `update_task(task_id, status, priority)` — تحديث حالة أو أولوية مهمة موجودة.
- `list_tasks(status, priority)` — تصفية المهام (`open`, `done`, `all`).
- `add_note(title, content, tags)` — حفظ ملاحظة جديدة.
- `search_notes(keyword)` — البحث عبر العنوان والمحتوى والوسوم (`LIKE`).

### ج. فصل الـ `Prompts` في [prompts.py](file:///D:/Code/ai-ml/agentic-systems-lab/projects/task-notes-agent/agent/utils/prompts.py)
فصل `SYSTEM_PROMPT` عن `nodes.py` يتيح تعديل تعليمات الوكيل وإصدار نسخ منها دون لمس منطق الرسم البياني.
