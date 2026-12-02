use serde::Serialize;
use std::{
  collections::HashMap,
  net::{SocketAddr, TcpStream},
  path::PathBuf,
  process::{Child, Command, Stdio},
  sync::Mutex,
  time::Duration,
};

struct ServiceDefinition {
  id: &'static str,
  label: &'static str,
  description: &'static str,
  cwd: &'static str,
  program: &'static str,
  args: &'static [&'static str],
  port: u16,
  url: &'static str,
}

#[derive(Default)]
struct AppState {
  processes: Mutex<HashMap<String, Child>>,
}

#[derive(Serialize)]
struct ServiceStatus {
  id: &'static str,
  label: &'static str,
  description: &'static str,
  port: u16,
  url: &'static str,
  running: bool,
  managed: bool,
}

const SERVICES: &[ServiceDefinition] = &[
  ServiceDefinition {
    id: "feedback-backend",
    label: "Feedback backend",
    description: "Lesson 16 FastAPI service",
    cwd: "16-user-feedback-loop/backend",
    program: "uv",
    args: &["run", "uvicorn", "main:app", "--reload", "--port", "8000"],
    port: 8000,
    url: "http://localhost:8000",
  },
  ServiceDefinition {
    id: "feedback-frontend",
    label: "Feedback frontend",
    description: "Lesson 16 Vite app",
    cwd: "16-user-feedback-loop/frontend",
    program: "npm",
    args: &["run", "dev", "--", "--host", "0.0.0.0", "--port", "4173"],
    port: 4173,
    url: "http://localhost:4173",
  },
];

fn repo_root() -> PathBuf {
  PathBuf::from(env!("CARGO_MANIFEST_DIR"))
    .parent()
    .and_then(|path| path.parent())
    .expect("src-tauri should live inside the repository")
    .to_path_buf()
}

fn service_by_id(service_id: &str) -> Result<&'static ServiceDefinition, String> {
  SERVICES
    .iter()
    .find(|service| service.id == service_id)
    .ok_or_else(|| format!("Unknown service: {service_id}"))
}

fn port_is_open(port: u16) -> bool {
  let address = SocketAddr::from(([127, 0, 0, 1], port));
  TcpStream::connect_timeout(&address, Duration::from_millis(200)).is_ok()
}

fn status_for(service: &'static ServiceDefinition, managed: bool) -> ServiceStatus {
  ServiceStatus {
    id: service.id,
    label: service.label,
    description: service.description,
    port: service.port,
    url: service.url,
    running: managed || port_is_open(service.port),
    managed,
  }
}

fn prune_exited_processes(processes: &mut HashMap<String, Child>) {
  processes.retain(|_, child| matches!(child.try_wait(), Ok(None)));
}

fn prepare_service_command(command: &mut Command) -> &mut Command {
  #[cfg(unix)]
  {
    use std::os::unix::process::CommandExt;
    command.process_group(0);
  }

  command
}

fn stop_service_child(mut child: Child) -> Result<(), String> {
  #[cfg(unix)]
  {
    let process_group = format!("-{}", child.id());
    let _ = Command::new("kill").args(["-TERM", &process_group]).status();
    let _ = child.wait();
    return Ok(());
  }

  #[cfg(not(unix))]
  {
    child
      .kill()
      .map_err(|error| format!("Could not stop service process: {error}"))?;
    let _ = child.wait();
    Ok(())
  }
}

#[tauri::command]
fn list_desktop_services(state: tauri::State<AppState>) -> Result<Vec<ServiceStatus>, String> {
  let mut processes = state
    .processes
    .lock()
    .map_err(|_| "Could not lock desktop service state".to_string())?;
  prune_exited_processes(&mut processes);

  Ok(SERVICES
    .iter()
    .map(|service| status_for(service, processes.contains_key(service.id)))
    .collect())
}

#[tauri::command]
fn start_desktop_service(service_id: String, state: tauri::State<AppState>) -> Result<ServiceStatus, String> {
  let service = service_by_id(&service_id)?;
  let mut processes = state
    .processes
    .lock()
    .map_err(|_| "Could not lock desktop service state".to_string())?;
  prune_exited_processes(&mut processes);

  if processes.contains_key(service.id) {
    return Ok(status_for(service, true));
  }

  if port_is_open(service.port) {
    return Err(format!("{} is already running on port {} outside this desktop session", service.label, service.port));
  }

  let mut command = Command::new(service.program);
  let child = prepare_service_command(
    command
      .args(service.args)
      .current_dir(repo_root().join(service.cwd))
      .stdin(Stdio::null())
      .stdout(Stdio::null())
      .stderr(Stdio::null()),
  )
    .spawn()
    .map_err(|error| format!("Could not start {}: {error}", service.label))?;

  processes.insert(service.id.to_string(), child);
  Ok(status_for(service, true))
}

#[tauri::command]
fn stop_desktop_service(service_id: String, state: tauri::State<AppState>) -> Result<ServiceStatus, String> {
  let service = service_by_id(&service_id)?;
  let mut processes = state
    .processes
    .lock()
    .map_err(|_| "Could not lock desktop service state".to_string())?;

  if let Some(child) = processes.remove(service.id) {
    stop_service_child(child).map_err(|error| format!("Could not stop {}: {error}", service.label))?;
  }

  Ok(status_for(service, false))
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
  tauri::Builder::default()
    .manage(AppState::default())
    .invoke_handler(tauri::generate_handler![
      list_desktop_services,
      start_desktop_service,
      stop_desktop_service,
    ])
    .setup(|app| {
      if cfg!(debug_assertions) {
        app.handle().plugin(
          tauri_plugin_log::Builder::default()
            .level(log::LevelFilter::Info)
            .build(),
        )?;
      }
      Ok(())
    })
    .run(tauri::generate_context!())
    .expect("error while running tauri application");
}
