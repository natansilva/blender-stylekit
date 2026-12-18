// Style 5 outline: inverted hull drawn as a second pass. Thickness per vertex comes from the
// alpha of the vertex colour (0 on small parts, 0.35 on the head, 1 on the body); blend
// shapes are applied before this, so the outline follows facial expressions.
shader_type spatial;
render_mode unshaded, cull_front;

uniform vec4 outline_color : source_color = vec4(0.169, 0.114, 0.086, 1.0);
uniform float thickness = 0.02;

void vertex() {
	VERTEX += NORMAL * thickness * COLOR.a;
}

void fragment() {
	ALBEDO = outline_color.rgb;
}
