"""GLSL shader that lights a textured body from the Sun, which sits at the world origin."""
from ursina import Shader

sunlit_shader = Shader(
    name="sunlit_shader",
    language=Shader.GLSL,
    vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec2 p3d_MultiTexCoord0;
out vec2 uvs;
out vec3 world_normal;
out vec3 world_pos;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uvs = p3d_MultiTexCoord0;
    world_pos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    world_normal = mat3(p3d_ModelMatrix) * p3d_Normal;
}
""",
    fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
uniform float ambient;
uniform float sun_strength;
in vec2 uvs;
in vec3 world_normal;
in vec3 world_pos;
out vec4 fragColor;

void main() {
    vec4 base = texture(p3d_Texture0, uvs) * p3d_ColorScale;
    vec3 to_sun = normalize(-world_pos);              // the Sun is at the origin
    float lambert = max(dot(normalize(world_normal), to_sun), 0.0);
    float light = ambient + sun_strength * lambert;
    fragColor = vec4(base.rgb * light, base.a);
}
""",
    default_input={"ambient": 0.14, "sun_strength": 1.05},
)
