local main_modifier = hyde and hyde.config.modifiers.main or "SUPER"

hl.bind(main_modifier .. " + H", hl.dsp.focus({ workspace = "r-1" }), {
  description = "[Workspaces|Navigation|Relative workspace] previous workspace",
})
hl.bind(main_modifier .. " + L", hl.dsp.focus({ workspace = "r+1" }), {
  description = "[Workspaces|Navigation|Relative workspace] next workspace",
})

hl.bind(main_modifier .. " + ALT + H", hl.dsp.window.move({ workspace = "r-1" }), {
  description = "[Workspaces|Move window to workspace|Relative workspace] move focused window to previous workspace",
})
hl.bind(main_modifier .. " + ALT + L", hl.dsp.window.move({ workspace = "r+1" }), {
  description = "[Workspaces|Move window to workspace|Relative workspace] move focused window to next workspace",
})
