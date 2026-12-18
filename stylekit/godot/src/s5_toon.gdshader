// Style 5 cel shading, matching Blender's Diffuse -> Shader to RGB -> constant ramp:
// brightness 0.45 / 0.75 / 1.0 of the vertex colour, by the luminance of the light that
// reaches the surface (times 0.8, the grey of Blender's Diffuse BSDF), light colour ignored.
// Godot runs light() once per light, so the floor is emitted and each light adds the steps
// it crosses; the world light Blender adds to the sum is the ambient_lum constant.
shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;

uniform float floor_level = 0.45;
uniform float mid_level = 0.75;
uniform float high_level = 1.0;
uniform float threshold_mid = 0.22;
uniform float threshold_high = 0.6;
uniform float ambient_lum = 0.11;

void fragment() {
	ALBEDO = COLOR.rgb;
	EMISSION = COLOR.rgb * floor_level;
}

void light() {
	vec3 received = LIGHT_COLOR / PI * ATTENUATION * max(dot(NORMAL, LIGHT), 0.0);
	float lum = 0.8 * dot(received, vec3(0.2126, 0.7152, 0.0722)) + ambient_lum;
	float step_up = step(threshold_mid, lum) * (mid_level - floor_level)
			+ step(threshold_high, lum) * (high_level - mid_level);
	DIFFUSE_LIGHT += vec3(step_up);
}
