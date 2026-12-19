package com.dinoworldteam.dinoworld.mixin.client;

import com.google.gson.JsonObject;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceProvider;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** The 1.21.1 vanilla emissive vertex program never reads the light map. */
@Mixin(ShaderInstance.class)
public abstract class EmissiveShaderMixin {
    @ModifyExpressionValue(
            method = "<init>(Lnet/minecraft/server/packs/resources/ResourceProvider;Ljava/lang/String;Lcom/mojang/blaze3d/vertex/VertexFormat;)V",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/util/GsonHelper;parse(Ljava/io/Reader;)Lcom/google/gson/JsonObject;"))
    private static JsonObject dinoworld$vanillaEmissiveInputs(JsonObject definition,
                                                               ResourceProvider resources, String shaderName) {
        ResourceLocation shader = ResourceLocation.parse(shaderName);
        if (!shader.getNamespace().equals("minecraft")
                || !shader.getPath().equals("rendertype_entity_translucent_emissive")) return definition;

        // A resource pack may provide just one stage and use Sampler2 there.
        for (String extension : new String[]{".json", ".vsh", ".fsh"}) {
            var file = shader.withPath("shaders/core/" + shader.getPath() + extension);
            var resource = resources.getResource(file);
            if (resource.isEmpty() || !"vanilla".equals(resource.get().sourcePackId())) return definition;
        }
        var samplers = definition.getAsJsonArray("samplers");
        if (samplers != null && samplers.size() == 3
                && "Sampler2".equals(samplers.get(2).getAsJsonObject().get("name").getAsString())) {
            samplers.remove(2);
        }
        return definition;
    }
}
