package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import software.bernie.geckolib.animation.AnimationState;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

@EventBusSubscriber(modid = DinoWorld.ID, value = Dist.CLIENT)
public final class DinosaurRenderers {
    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        for (var entry : DinoRegistry.ENTRIES) {
            Species species = entry.species();
            event.registerEntityRenderer(entry.type().get(), context -> {
                var renderer = new GeoEntityRenderer<Dinosaur>(context, new Model(species));
                return renderer.withScale(species.scale());
            });
        }
    }

    private static final class Model extends GeoModel<Dinosaur> {
        private final ResourceLocation geometry, texture, animation;

        Model(Species species) {
            geometry = DinoWorld.id("geo/" + species.rig() + ".geo.json");
            texture = DinoWorld.id("textures/entity/" + species.id() + ".png");
            animation = DinoWorld.id("animations/" + species.rig() + ".animation.json");
        }

        @Override public ResourceLocation getModelResource(Dinosaur dinosaur) { return geometry; }
        @Override public ResourceLocation getTextureResource(Dinosaur dinosaur) { return texture; }
        @Override public ResourceLocation getAnimationResource(Dinosaur dinosaur) { return animation; }

        @Override
        public void setCustomAnimations(Dinosaur dinosaur, long instanceId, AnimationState<Dinosaur> state) {
            getBone("plumes").ifPresent(bone -> bone.setHidden(!"pounce".equals(dinosaur.species().behavior())));
        }
    }
}
