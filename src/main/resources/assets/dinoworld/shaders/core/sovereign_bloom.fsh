#version 150

uniform sampler2D Sampler0;
uniform float Pass;
uniform vec2 MaskSize;
in vec4 colour;
in vec2 uv;
out vec4 fragColor;

// Separable two-radius blur. The tight kernel catches tiny eyes and the
// wider tail softens the silhouettes without brightening the entire scene.
vec3 blur(vec2 axis) {
    vec3 sum = texture(Sampler0, uv).rgb * 0.144;
    for (int i = 0; i < 9; i++) {
        float x = 1.5 + 2.0 * float(i);
        float weight = 0.203 * exp(-x*x/16.0) + 0.061 * exp(-x*x/137.0);
        vec2 offset = axis * x;
        sum += weight * (texture(Sampler0, uv + offset).rgb + texture(Sampler0, uv - offset).rgb);
    }
    return sum;
}

void main() {
    if (Pass < 1.5) {
        if (Pass < 0.5) {
            float depth = texture(Sampler0, gl_FragCoord.xy / MaskSize).r;
            if (gl_FragCoord.z > depth + 0.000018) discard;
        }
        fragColor = colour;
        return;
    }
    vec2 pixel = clamp(MaskSize.y / 480.0, 0.68, 2.25) / MaskSize;
    if (Pass < 2.5) {
        fragColor = vec4(blur(vec2(pixel.x, 0.0)), 1.0);
    } else {
        vec3 halo = blur(vec2(0.0, pixel.y));
        // A first-person blade covers far more screen space than a distant one.
        float gain = Pass > 3.5 ? 0.47 : 0.84;
        fragColor = vec4(gain * halo / (1.0 + 1.75 * max(halo.r,max(halo.g,halo.b))), 0.0);
    }
}
