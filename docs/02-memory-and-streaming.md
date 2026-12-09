# الذاكرة الدائمة والبث المتدفق (`Persistent Memory & Streaming`)

## 1. الذاكرة الدائمة (`SqliteSaver` و`AsyncSqliteSaver`)

على عكس `MemorySaver` التي تعيش في الذاكرة العشوائية وتضيع عند إغلاق التطبيق، يحفظ المشروع حالة كل محادثة في `data/checkpoints.db`:
- **التشغيل المتزامن (`graph.py` / `LangGraph Studio`):** يستخدم `SqliteSaver` عبر `build_sync_checkpointer(checkpoint_db)`.
- **التشغيل غير المتزامن (`apps/cli.py` / `apps/streamlit_app.py`):** يستخدم `AsyncSqliteSaver.from_conn_string(...)` المتوافق مع `astream_events`.
- **عزل الجلسات بـ `thread_id`:** كل جلسة (مثل `work-session` أو `personal`) تحتفظ بسجلها المستقل؛ وعند إغلاق التطبيق وإعادة فتحه بنفس `thread_id` يسترجع الوكيل آخر `Checkpoint` عبر `graph.get_state(...)` ويكمل المحادثة بسلاسة.

---

## 2. البث الحي للأحداث والتوكنز (`astream_events v2`)

```mermaid
sequenceDiagram
    participant UI as CLI / Streamlit UI
    participant G as StateGraph (AsyncSqliteSaver)
    participant T as ToolNode
    participant LLM as ChatGroq

    UI->>G: astream_events(input, thread_id, version="v2")
    G->>LLM: Decide action
    G->>T: Execute tool
    G-->>UI: on_tool_start ("Running tool: add_task...")
    T-->>G: Saved task #1
    G-->>UI: on_tool_end (Clear status)
    G->>LLM: Generate final reply
    loop Token Stream (langgraph_node == "agent")
        LLM-->>G: AIMessageChunk
        G-->>UI: on_chat_model_stream (token)
    end
```

### لماذا نفلتر `metadata["langgraph_node"] == "agent"`؟
لضمان بث توكنز الرد النهائي الموجه للمستخدم فقط، وتجنب تسريب أي مخرجات وسيطة أو حزم داخلية أثناء استدعاء الأدوات.
