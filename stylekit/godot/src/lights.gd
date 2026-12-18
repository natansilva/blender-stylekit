extends RefCounted
## Recreates the lights of a stylekit export (lights.json) in Godot, converting Blender units.
## Calibrated one component at a time against Blender renders (linear light, within a few %):
## - sun: Blender's strength is irradiance that a diffuse surface returns divided by PI, while
##   Godot's energy enters the diffuse as is, so 1/PI;
## - world: Godot's ambient colour at energy 1 matches Blender's world colour;
## - point lights: 0.0115 per watt with a 6 m range. Theory says 1/(4 PI^2) per watt, but EEVEE
##   cuts lights off under its light threshold and Godot does not; the fit is ~2.2x lower.
## Blender colours are linear and Godot's light/environment colours sRGB, hence linear_to_srgb().
## Each factor can be overridden with an environment variable (SUN_SCALE, WATT_SCALE,
## AMBIENT_ENERGY) to recalibrate. Use: const Lights = preload("res://stylekit/lights.gd")

const OMNI_RANGE := 6.0


static func env_float(name: String, default: float) -> float:
	return float(OS.get_environment(name)) if OS.has_environment(name) else default


static func load_json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


static func environment(lights: Dictionary) -> WorldEnvironment:
	var c: Array = lights["world_color"]
	var s: float = lights["world_strength"]
	var world := Color(c[0] * s, c[1] * s, c[2] * s)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = world.linear_to_srgb()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = world.linear_to_srgb()
	env.ambient_light_energy = env_float("AMBIENT_ENERGY", 1.0)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var node := WorldEnvironment.new()
	node.environment = env
	return node


static func sun(sun_data: Dictionary) -> DirectionalLight3D:
	var light := DirectionalLight3D.new()
	var c: Array = sun_data["color"]
	light.light_color = Color(c[0], c[1], c[2]).linear_to_srgb()
	light.light_energy = sun_data["strength"] * env_float("SUN_SCALE", 1.0 / PI)
	light.light_angular_distance = sun_data["angle_deg"]
	light.shadow_enabled = true
	var d: Array = sun_data["direction"]
	light.basis = Basis.looking_at(Vector3(d[0], d[1], d[2]), Vector3.UP)
	return light


## A point light; no shadow, as in Blender (a lantern's own body would block it).
static func omni(p: Dictionary) -> OmniLight3D:
	var light := OmniLight3D.new()
	var c: Array = p["color"]
	var pos: Array = p["position"]
	light.position = Vector3(pos[0], pos[1], pos[2])
	light.light_color = Color(c[0], c[1], c[2]).linear_to_srgb()
	light.light_energy = p["watts"] * env_float("WATT_SCALE", 0.0115)
	light.light_size = p["radius"]
	light.omni_range = OMNI_RANGE
	light.shadow_enabled = false
	return light
