#version 150

in vec3 Position;
in vec4 Color;
uniform mat4 SourceProjection;
uniform float Pass;
out vec4 colour;
out vec2 uv;

void main() {
    gl_Position = Pass < 1.5 ? SourceProjection * vec4(Position, 1.0) : vec4(Position, 1.0);
    colour = Color;
    uv = Position.xy * 0.5 + 0.5;
}
