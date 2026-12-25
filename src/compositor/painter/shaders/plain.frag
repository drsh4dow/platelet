#version 450
#extension GL_EXT_samplerless_texture_functions : require

layout(set = 0, binding = 2) uniform texture2D textures[256];
layout(location = 0) flat in uint item;
layout(location = 1) flat in ivec2 shift;
layout(location = 0) out vec4 color;

void main() { color = vec4(texelFetch(textures[item], ivec2(gl_FragCoord.xy) + shift, 0).rgb, 1.0); }
