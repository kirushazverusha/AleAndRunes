class_name ActiveSpellController
extends RefCounted

## Pure state machine for the active spell and the temporary bottle charge.
## Battle.gd owns targeting, damage and visuals. This class owns availability.

const MAX_CHARGE := 1.0

var patron := "none"
var charge := 0.5
var used := false
var bottle_ready := false
var bottle_used := false
var _source_count := 0
var _source_spawned := 0

func begin_wave(source_count: int, has_bottle := false) -> void:
	_source_count = maxi(0, source_count)
	_source_spawned = 0
	charge = 0.5 if _source_count > 0 else 0.0
	used = false
	bottle_ready = has_bottle
	bottle_used = false

## Compatibility helpers used by Battle.gd.
func reset_for_wave() -> void:
	begin_wave(_source_count, bottle_ready)

func advance(progress: float) -> void:
	if _source_count <= 0:
		_source_count = 100
	_source_spawned = clampi(roundi(clampf(progress, 0.0, 1.0) * _source_count), 0, _source_count)
	charge = clampf(0.5 + 0.5 * clampf(progress, 0.0, 1.0), 0.5, 1.0)

func consume() -> bool:
	return bool(cast().get("ok", false))

func consume_bottle() -> bool:
	return bool(cast_bottle().get("ok", false))

func cast_mode() -> String:
	return "chain" if charge >= 1.0 else "point"

var bottle_available: bool:
	get:
		return bottle_ready and not bottle_used

func report_source_spawned(count := 1) -> float:
	if _source_count <= 0:
		return charge
	_source_spawned = clampi(_source_spawned + maxi(0, count), 0, _source_count)
	charge = clampf(0.5 + 0.5 * float(_source_spawned) / float(maxi(1, _source_count)), 0.5, 1.0)
	return charge

func can_cast() -> bool:
	return not used and charge >= 0.5

func can_chain() -> bool:
	return can_cast() and charge >= 1.0

func cast() -> Dictionary:
	if not can_cast():
		return {"ok": false, "kind": "none", "charge": charge}
	used = true
	var full := charge >= 1.0
	var kind := _spell_kind(full)
	return {"ok": true, "kind": kind, "full": full, "charge": charge,
		"targets": 2 if full and kind == "lightning_chain" else 1}

func cast_bottle() -> Dictionary:
	if not bottle_ready or bottle_used:
		return {"ok": false, "kind": "bottle_lightning"}
	bottle_used = true
	bottle_ready = false
	return {"ok": true, "kind": "bottle_lightning", "targets": 1, "full": false}

func end_wave() -> void:
	charge = 0.0
	bottle_ready = false

func _spell_kind(full: bool) -> String:
	match patron:
		"odin": return "odin_mark_pair" if full else "odin_mark"
		"freyja": return "freyja_shield_restore" if full else "freyja_shield"
		"loki": return "loki_illusion_long" if full else "loki_illusion"
		_: return "lightning_chain" if full else "lightning"
