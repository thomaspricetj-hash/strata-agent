use memory_system::core::CompressionMemory;
use std::io::{self, Read, Write};

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 2 {
        eprintln!("Usage: memory_compress <compress|decompress>");
        std::process::exit(1);
    }
    let mode = &args[1];
    let mut comp = CompressionMemory::new();
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    let output = match mode.as_str() {
        "compress" => comp.compress(input),
        "decompress" => comp.decompress(input)?,
        _ => {
            eprintln!("Unknown mode");
            std::process::exit(1);
        }
    };
    io::stdout().write_all(&output)?;
    Ok(())
}
