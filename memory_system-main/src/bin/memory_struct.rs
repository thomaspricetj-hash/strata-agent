use memory_system::MemorySystem;
use memory_system::core::{MemoryId, MemoryItem};
use serde_json::{json, Value};
use std::io::{self, Read, Write};
use std::time::SystemTime;

fn make_item(text: &str) -> MemoryItem {
    let id = SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_nanos() as u64;
    MemoryItem::new_text(MemoryId(id), text.to_string())
}

fn main() -> anyhow::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let req: Value = serde_json::from_str(&input)?;
    let cmd = req.get("cmd").and_then(|v| v.as_str()).unwrap_or("");
    let mut mem = MemorySystem::new();

    let resp = match cmd {
        "link" => {
            let mut sm = mem.structural_memory.write();
            let item_id = req["item_id"].as_u64().unwrap_or(0);
            let chapter_id = req["chapter_id"].as_u64().unwrap_or(0);
            let ok = sm.link_to_chapter(MemoryId(item_id), chapter_id as u64);
            json!({"ok": ok})
        }
        "summarize" => {
            let mut sm = mem.structural_memory.write();
            let item_id = req["item_id"].as_u64().unwrap_or(0);
            let content = req["content"].as_str().unwrap_or("");
            let summary = sm.summarize_and_budget(MemoryId(item_id), content);
            json!({"summary": summary})
        }
        "prune" => {
            let mut sm = mem.structural_memory.write();
            let ids = req["ids"].as_array().unwrap_or(&vec![]).iter().map(|v| MemoryId(v.as_u64().unwrap_or(0))).collect::<Vec<_>>();
            sm.prune_dead(&ids);
            json!({"pruned": ids.len()})
        }
        "retrieve" => {
            let sm = mem.structural_memory.read();
            let chapter_id = req["chapter_id"].as_u64().unwrap_or(0);
            let k = req["k"].as_u64().unwrap_or(10) as usize;
            let items = sm.get_relevant_from_chapter(chapter_id as u64, k);
            json!({"items": items.iter().map(|id| id.0).collect::<Vec<_>>()})
        }
        "budget" => {
            let mut sm = mem.structural_memory.write();
            let b = req["budget"].as_u64().unwrap_or(512) as usize;
            sm.set_token_budget(b);
            json!({"budget": sm.token_budget()})
        }
        // Journal
        "journal_record" => {
            let text = req["text"].as_str().unwrap_or("");
            let item = make_item(text);
            let mut journal = mem.journal.write();
            journal.record(item.clone());
            json!({"ok": true, "id": item.meta.id.0})
        }
        "journal_last" => {
            let journal = mem.journal.read();
            if let Some(item) = journal.last() {
                let payload = match &item.payload {
                    memory_system::core::MemoryPayload::Text(t) => t.clone(),
                    _ => String::new(),
                };
                json!({"text": payload, "id": item.meta.id.0})
            } else {
                json!({"text": ""})
            }
        }
        // Diary
        "diary_add" => {
            let text = req["text"].as_str().unwrap_or("");
            let item = make_item(text);
            let mut diary = mem.diary.write();
            diary.add(item.clone());
            json!({"ok": true, "id": item.meta.id.0})
        }
        "diary_list" => {
            let diary = mem.diary.read();
            let texts: Vec<String> = diary.list().iter().filter_map(|it| {
                if let memory_system::core::MemoryPayload::Text(t) = &it.payload {
                    Some(t.clone())
                } else { None }
            }).collect();
            json!({"notes": texts})
        }
        // Day Planner
        "day_add" => {
            let date = req["date"].as_str().unwrap_or("");
            let text = req["text"].as_str().unwrap_or("");
            let item = make_item(text);
            let mut planner = mem.day_planner.write();
            planner.add(date, item.clone());
            json!({"ok": true, "date": date, "id": item.meta.id.0})
        }
        "day_get" => {
            let date = req["date"].as_str().unwrap_or("");
            let planner = mem.day_planner.read();
            if let Some(items) = planner.get(date) {
                let texts: Vec<String> = items.iter().filter_map(|it| {
                    if let memory_system::core::MemoryPayload::Text(t) = &it.payload {
                        Some(t.clone())
                    } else { None }
                }).collect();
                json!({"date": date, "items": texts})
            } else {
                json!({"date": date, "items": []})
            }
        }
        "day_dates" => {
            let planner = mem.day_planner.read();
            json!({"dates": planner.list_dates()})
        }
        _ => json!({"error": "unknown cmd"}),
    };

    let out = serde_json::to_string(&resp)?;
    io::stdout().write_all(out.as_bytes())?;
    Ok(())
}
