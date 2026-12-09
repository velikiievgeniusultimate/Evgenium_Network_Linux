mod cli;
mod framing;
mod metrics;
mod tls;
mod tunnel;

use anyhow::{Context, Result};
use clap::Parser;
use cli::{Args, Mode};
use metrics::Metrics;
use tokio::net::TcpListener;
use tokio::sync::watch;

async fn wait_for_shutdown(tx: watch::Sender<bool>) {
    let mut sigterm =
        tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()).ok();
    let mut sigint = tokio::signal::unix::signal(tokio::signal::unix::SignalKind::interrupt()).ok();

    tokio::select! {
        _ = async {
            match sigterm.as_mut() {
                Some(s) => s.recv().await,
                None => std::future::pending::<Option<()>>().await,
            }
        } => {}
        _ = async {
            match sigint.as_mut() {
                Some(s) => s.recv().await,
                None => std::future::pending::<Option<()>>().await,
            }
        } => {}
    }
    let _ = tx.send(true);
}

#[tokio::main]
async fn main() -> Result<()> {
    let args = Args::parse();
    let metrics = Metrics::new();

    // Bind optional --metrics listener upfront before entering tunnel loop.
    let metrics_listener = match args.metrics {
        Some(addr) => Some(
            TcpListener::bind(addr)
                .await
                .with_context(|| format!("failed to bind metrics listener on {addr}"))?,
        ),
        None => None,
    };

    let (shutdown_tx, shutdown_rx) = watch::channel(false);
    tokio::spawn(wait_for_shutdown(shutdown_tx));

    match args.mode {
        Mode::Server => tunnel::run_server(args, metrics, metrics_listener, shutdown_rx).await,
        Mode::Client => tunnel::run_client(args, metrics, metrics_listener, shutdown_rx).await,
    }
}
