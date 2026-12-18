class_name DamageResolver
extends RefCounted

static func resolve_defended_damage(enemy: Enemy, amount: float, school: String, delivery: String, armor_pierce: float) -> float:
	if not enemy.alive or amount <= 0.0:
		return 0.0
	if "periodic_shield" in enemy.abilities and enemy.shield_active > 0.0:
		return 0.0
	if ("nix_bond" in enemy.abilities or "aegir_tide" in enemy.abilities) and enemy.nix_invulnerable:
		return 0.0

	var shred: float = enemy.mark_resist_shred if enemy.mark_timer > 0.0 else 0.0
	var no_dodge: bool = enemy.mark_no_dodge and enemy.mark_timer > 0.0

	if delivery == "projectile" and not no_dodge:
		if "evasive" in enemy.abilities and randf() < float(enemy.get_ability_cfg("evasive").get("dodge_chance", 0.20)):
			return 0.0
		if "projectile_dodge_25" in enemy.abilities and randf() < float(enemy.get_ability_cfg("projectile_dodge_25").get("dodge_chance", 0.25)):
			return 0.0

	if "wooden_shield" in enemy.abilities and school == "physical" and delivery == "projectile":
		var shield_mult: float = float(enemy.get_ability_cfg("wooden_shield").get("damage_multiplier", 0.60))
		amount *= 1.0 - (1.0 - shield_mult) * (1.0 - clampf(armor_pierce + shred, 0.0, 1.0))

	if "armor" in enemy.abilities and delivery != "poison":
		var reduction: float = (1.0 - float(enemy.get_ability_cfg("armor").get("damage_multiplier", 0.70))) * maxf(0.0, 1.0 - armor_pierce - shred)
		amount *= (1.0 - reduction)

	if "flying" in enemy.abilities and delivery == "aura":
		amount *= float(enemy.get_ability_cfg("flying").get("aura_damage_multiplier", 0.50))

	if "phys_resist_25" in enemy.abilities and school == "physical":
		var r_phys: float = (1.0 - float(enemy.get_ability_cfg("phys_resist_25").get("damage_multiplier", 0.75))) * maxf(0.0, 1.0 - shred)
		amount *= (1.0 - r_phys)

	if "magic_resist_25" in enemy.abilities and school == "magic":
		var r_mag: float = (1.0 - float(enemy.get_ability_cfg("magic_resist_25").get("damage_multiplier", 0.75))) * maxf(0.0, 1.0 - shred)
		amount *= (1.0 - r_mag)

	if "lindworm_scales" in enemy.abilities:
		var scales: Dictionary = enemy.get_ability_cfg("lindworm_scales")
		var low_hp: bool = (enemy.hp / maxf(1.0, enemy.max_hp)) < float(scales.get("low_hp_threshold", 0.50))
		if low_hp and delivery == "splash" and randf() < float(scales.get("low_hp_splash_dodge", 0.25)):
			return 0.0
		if school == "magic":
			amount *= float(scales.get("low_hp_magic_mult", 0.50) if low_hp else scales.get("base_magic_mult", 0.75))

	if school == "physical" and enemy.fracture_stacks > 0 and delivery != "poison":
		amount *= 1.0 + enemy.fracture_stacks * enemy.fracture_bonus

	return amount

static func resolve_total_damage(enemy: Enemy, amount: float, school: String, delivery: String, armor_pierce: float) -> float:
	if not enemy.alive or amount <= 0.0:
		return 0.0
	if school in ["hybrid", "poison"]:
		amount = resolve_defended_damage(enemy, amount * 0.5, "physical", delivery, armor_pierce) + resolve_defended_damage(enemy, amount * 0.5, "magic", delivery, armor_pierce)
		if school == "poison" and "poison_resist" in enemy.abilities:
			amount *= float(enemy.get_ability_cfg("poison_resist").get("damage_multiplier", 0.50))
	else:
		amount = resolve_defended_damage(enemy, amount, school, delivery, armor_pierce)

	if enemy.event_resist_bonus > 0.0:
		amount *= maxf(0.1, 1.0 - enemy.event_resist_bonus)
	amount *= enemy.event_incoming_mult

	if MatchState.strongest_target_bonus > 0.0 and ("boss" in enemy.abilities or (enemy.hp / maxf(1.0, enemy.max_hp)) > 0.70):
		amount *= (1.0 + MatchState.strongest_target_bonus)

	if enemy.mark_timer > 0.0:
		amount *= enemy.mark_factor

	return amount
