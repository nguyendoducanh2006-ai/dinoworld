package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.gameplay.EraBoss;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

@EventBusSubscriber(modid = DinoWorld.ID, value = Dist.CLIENT, bus = EventBusSubscriber.Bus.MOD)
public final class DinosaurRenderers {
    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        for (var boss : List.of(com.dinoworldteam.dinoworld.gameplay.TimeTravel.TYRANT, com.dinoworldteam.dinoworld.gameplay.TimeTravel.ALPHA)) {
            event.registerEntityRenderer(boss.get(), ctx -> new GeoEntityRenderer<EraBoss>(ctx, new BossModel()).withScale(1.65f));
        }
        for (var entry : DinoRegistry.ENTRIES) {
            Species species = entry.species();
            event.registerEntityRenderer(entry.type().get(), context -> new DinosaurRenderer(context, species));
        }
    }

    @SubscribeEvent
    public static void registerScreens(RegisterMenuScreensEvent event) {
        event.register(Expansion.LAB_MENU.get(), LabScreen::new);
    }

    private static final class DinosaurRenderer extends GeoEntityRenderer<Dinosaur> {
        private final Species species;

        DinosaurRenderer(EntityRendererProvider.Context ctx, Species species) {
            super(ctx, new Model(species));
            this.species = species;
            this.scaleWidth = species.scale();
            this.scaleHeight = species.scale();
        }

        @Override
        public void preRender(PoseStack poseStack, Dinosaur animatable, BakedGeoModel model,
                              MultiBufferSource bufferSource, VertexConsumer buffer, boolean isReRender,
                              float partialTick, int packedLight, int packedOverlay, int colour) {
            float s = species.scale() * animatable.growthScale();
            this.scaleWidth = s;
            this.scaleHeight = s;
            super.preRender(poseStack, animatable, model, bufferSource, buffer, isReRender,
                    partialTick, packedLight, packedOverlay, colour);
        }

        @Override
        public void render(Dinosaur entity, float entityYaw, float partialTick,
                           PoseStack poseStack, MultiBufferSource bufferSource, int packedLight) {
            super.render(entity, entityYaw, partialTick, poseStack, bufferSource, packedLight);
            if (entity.museum()) return;
            double distSq = this.entityRenderDispatcher.distanceToSqr(entity);
            if (distSq > 225.0) return;

            var mc = Minecraft.getInstance();
            boolean show = distSq <= 64.0
                    || entity.owner() != null
                    || entity.isBaby()
                    || entity.stunted()
                    || entity.hunger() < 90
                    || entity.friendliness() < 50
                    || entity == mc.crosshairPickEntity;
            if (!show) return;

            renderOverheadHud(entity, poseStack, bufferSource, packedLight);
        }

        private void renderOverheadHud(Dinosaur entity, PoseStack poseStack, MultiBufferSource buffer, int packedLight) {
            List<Component> rows = new ArrayList<>(4);
            if (entity.saddled()) {
                rows.add(Component.translatable("hud.dinoworld.saddled").withColor(0xFFFFD15C));
            }
            if (entity.growth() < 100 || entity.stunted()) {
                int color = entity.stunted() ? 0xFFC880FF : 0xFF55E6FF;
                String prefix = entity.stunted() ? "★ MINI " : "▲ ";
                rows.add(Component.literal(prefix + entity.growth() + "%").withColor(color));
            }

            int h = entity.hunger();
            int hColor = h >= 65 ? 0xFF66E67A : h >= 40 ? 0xFFFFC94D : 0xFFFF5555;
            rows.add(buildBarRow("hud.dinoworld.hunger", h, hColor, false));

            int f = entity.friendliness();
            int fColor = f >= 50 ? 0xFF6AE8B0 : f >= 25 ? 0xFFFFA84D : 0xFFFF4D6D;
            rows.add(buildBarRow("hud.dinoworld.friend", f, fColor, f < 25));

            Font font = this.getFont();
            poseStack.pushPose();
            poseStack.translate(0.0, entity.getBbHeight() + 0.42 + (rows.size() - 2) * 0.14, 0.0);
            poseStack.mulPose(this.entityRenderDispatcher.cameraOrientation());
            poseStack.scale(0.022f, -0.022f, 0.022f);
            var mat = poseStack.last().pose();
            int y = -(rows.size() - 1) * 10;
            for (Component row : rows) {
                float x = -font.width(row) / 2.0f;
                font.drawInBatch(row, x, y, 0xFFFFFFFF, false, mat, buffer, Font.DisplayMode.NORMAL, 0xA8101620, packedLight);
                y += 10;
            }
            poseStack.popPose();
        }

        private static Component buildBarRow(String labelKey, int value, int barColor, boolean warn) {
            int filled = Math.clamp((value + 5) / 10, 0, 10);
            var c = Component.translatable(labelKey).withColor(0xFFD2DCE8)
                    .append(Component.literal(" "))
                    .append(Component.literal("■".repeat(filled)).withColor(barColor))
                    .append(Component.literal("□".repeat(10 - filled)).withColor(0xFF4F5D6E))
                    .append(Component.literal(" " + value + "%" + (warn ? " !" : "")).withColor(barColor));
            return c;
        }
    }

    private static final class BossModel extends GeoModel<EraBoss> {
        public ResourceLocation getModelResource(EraBoss boss) { return DinoWorld.id("geo/bosses/" + boss.id() + ".geo.json"); }
        public ResourceLocation getAnimationResource(EraBoss boss) { return DinoWorld.id("animations/bosses/" + boss.id() + ".animation.json"); }
        public ResourceLocation getTextureResource(EraBoss boss) { return DinoWorld.id("textures/entity/bosses/" + boss.id() + (boss.getHealth() <= 200 ? "_enraged" : "") + ".png"); }
    }

    private static final class Model extends GeoModel<Dinosaur> {
        private final ResourceLocation geometry, animation;
        private BakedGeoModel loaded;

        Model(Species species) {
            geometry = DinoWorld.id("geo/" + species.id() + ".geo.json");
            animation = DinoWorld.id("animations/" + species.id() + ".animation.json");
        }

        @Override public ResourceLocation getModelResource(Dinosaur dinosaur) { return geometry; }
        @Override public ResourceLocation getTextureResource(Dinosaur dinosaur) { String id = dinosaur.species().id(); return DinoWorld.id("textures/entity/" + id + "/" + id + "_" + dinosaur.skin() + ".png"); }
        @Override public ResourceLocation getAnimationResource(Dinosaur dinosaur) { return animation; }

        @Override
        public BakedGeoModel getBakedModel(ResourceLocation location) {
            var model = super.getBakedModel(location);
            if (model != loaded) {
                BlockbenchMesh.attach(model, location);
                loaded = model;
            }
            return model;
        }
    }
}
