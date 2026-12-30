#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

struct BackendProcess(Mutex<Child>);

fn allocate_loopback_port() -> Result<u16, Box<dyn Error>> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    Ok(listener.local_addr()?.port())
}

fn backend_path(app: &tauri::AppHandle) -> Result<PathBuf, Box<dyn Error>> {
    if let Some(path) = std::env::var_os("VIDEO_CONVERTER_BACKEND") {
        return Ok(PathBuf::from(path));
    }

    let mut bundled = app.path().resource_dir()?.join("video-converter-backend");
    #[cfg(target_os = "windows")]
    bundled.set_extension("exe");

    if bundled.is_file() {
        return Ok(bundled);
    }

    Err(format!("VideoConverter backend sidecar was not found: {}", bundled.display()).into())
}

fn backend_is_ready(port: u16) -> bool {
    let address = format!("127.0.0.1:{port}");
    let Ok(mut stream) = TcpStream::connect_timeout(
        &address.parse().expect("loopback socket address is valid"),
        Duration::from_millis(300),
    ) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_secs(1)));
    if stream
        .write_all(b"GET /api/health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
        .is_err()
    {
        return false;
    }
    let mut reader = BufReader::new(stream);
    let mut status = String::new();
    reader.read_line(&mut status).is_ok() && status.contains(" 200 ")
}

fn wait_for_backend(port: u16, child: &mut Child) -> Result<(), Box<dyn Error>> {
    let deadline = Instant::now() + Duration::from_secs(20);
    while Instant::now() < deadline {
        if let Some(status) = child.try_wait()? {
            return Err(format!("VideoConverter backend exited during startup: {status}").into());
        }
        if backend_is_ready(port) {
            return Ok(());
        }
        thread::sleep(Duration::from_millis(100));
    }
    let _ = child.kill();
    let _ = child.wait();
    Err("VideoConverter backend did not become ready within 20 seconds".into())
}

fn stop_backend(app: &tauri::AppHandle) {
    if let Some(state) = app.try_state::<BackendProcess>() {
        if let Ok(mut child) = state.0.lock() {
            let _ = child.kill();
            let _ = child.wait();
        }
    }
}

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            let port = allocate_loopback_port()?;
            let port_text = port.to_string();
            let executable = backend_path(app.handle())?;
            let mut child = Command::new(&executable)
                .args(["--host", "127.0.0.1", "--port", &port_text, "--no-browser"])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .map_err(|error| {
                    format!("Could not start backend {}: {error}", executable.display())
                })?;

            if let Err(error) = wait_for_backend(port, &mut child) {
                let _ = child.kill();
                let _ = child.wait();
                return Err(error.into());
            }

            app.manage(BackendProcess(Mutex::new(child)));
            let url = format!("http://127.0.0.1:{port}/");
            WebviewWindowBuilder::new(app, "main", WebviewUrl::External(url.parse()?))
                .title("VideoConverter")
                .inner_size(1200.0, 850.0)
                .min_inner_size(900.0, 650.0)
                .resizable(true)
                .build()?;
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building VideoConverter Tauri shell")
        .run(|app, event| {
            if let tauri::RunEvent::Exit = event {
                stop_backend(app);
            }
        });
}
