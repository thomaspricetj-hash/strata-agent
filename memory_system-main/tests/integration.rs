use memory_system::{runtime, api};
use memory_system::SimpleAgent;

#[test]
fn end_to_end_thinking_flow() {
    let mem = runtime::build_memory_system();
    let agent = SimpleAgent;

    let id = api::add_stm_text(&mem, "hello world".to_string());
    assert!(id.0 > 0);

    let decision = runtime::run_agent_once(&agent, &mem, "urgent: hello");
    assert!(decision.confidence >= 0.0);
}
