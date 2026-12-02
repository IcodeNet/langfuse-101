use tauri::Manager;

#[tauri::command]
fn window_action(app: tauri::AppHandle, action: String) -> Result<(), String> {
  let window = app
    .get_webview_window("main")
    .ok_or_else(|| "Main window not found".to_string())?;

  match action.as_str() {
    "minimize" => window
      .minimize()
      .map_err(|error| format!("Could not minimize window: {error}")),
    "toggleMaximize" => {
      let maximized = window
        .is_maximized()
        .map_err(|error| format!("Could not read maximize state: {error}"))?;

      if maximized {
        window
          .unmaximize()
          .map_err(|error| format!("Could not restore window: {error}"))
      } else {
        window
          .maximize()
          .map_err(|error| format!("Could not maximize window: {error}"))
      }
    }
    "close" => window
      .close()
      .map_err(|error| format!("Could not close window: {error}")),
    _ => Err(format!("Unknown window action: {action}")),
  }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
  tauri::Builder::default()
    .invoke_handler(tauri::generate_handler![window_action])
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
