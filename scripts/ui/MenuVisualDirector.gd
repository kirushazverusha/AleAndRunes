class_name MenuVisualDirector
extends RefCounted

static func apply_theme(bg_rect: ColorRect, menu_card: PanelContainer, title_lbl: Label, difficulty_id: String, god_id: String) -> void:
	var god_cfg: Dictionary = GameData.PATRON_GODS.get(god_id, {})
	var accent_col: Color = god_cfg.get("color", UiTheme.COL_GOLD)
	var bg_col: Color = UiTheme.COL_BG

	match difficulty_id:
		"harsh_winter":
			bg_col = Color("#0d1b2a")
		"endless_ragnarok":
			bg_col = Color("#1f1116")
		"elemental":
			bg_col = Color("#171326")


	if god_id != "none":
		bg_col = bg_col.lerp(accent_col, 0.08)

	if is_instance_valid(bg_rect):
		bg_rect.color = bg_col
	if is_instance_valid(menu_card):
		UiTheme.style_panel(menu_card, UiTheme.COL_PANEL_DARK, accent_col if god_id != "none" else UiTheme.COL_BORDER, 12)
	if is_instance_valid(title_lbl):
		title_lbl.modulate = accent_col if god_id != "none" else UiTheme.COL_GOLD
