package com.dinoworldteam.dinoworld.client;
import com.dinoworldteam.dinoworld.gameplay.DinoConfig;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.gameplay.EndgameBossGear;
import com.dinoworldteam.dinoworld.gameplay.EraBoss;
import com.dinoworldteam.dinoworld.gameplay.TimeTravel;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import com.dinoworldteam.dinoworld.gameplay.SculkSovereignBoss;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.Block;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.animatable.GeoAnimatable;
import software.bernie.geckolib.model.DefaultedGeoModel;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

public final class DinosaurRenderers {
    public static void register() {
        for (var boss : List.of(TimeTravel.TYRANT, TimeTravel.ALPHA)) {
            EntityRendererRegistry.register(boss.get(), ctx -> new EraBossRenderer(ctx, boss.getId().getPath()).withScale(boss.get() == TimeTravel.TYRANT.get() ? 1.48f : 1.65f));
        }
        EntityRendererRegistry.register(EndgameBossGear.SCULK_SOVEREIGN.get(), ctx ->
                new SculkSovereignRenderer(ctx).withScale(1.56f));
        for (var entry : DinoRegistry.ENTRIES) {
            Species species = entry.species();
            EntityRendererRegistry.register(entry.type().get(), context -> new DinosaurRenderer(context, species));
        }
        MenuScreens.register(Expansion.LAB_MENU.get(), LabScreen::new);
        KeyBindingHelper.registerKeyBinding(DinoGunClient.RELOAD_KEY);
        KeyBindingHelper.registerKeyBinding(DinoGunClient.MOUNT_ATTACK_KEY);
        KeyBindingHelper.registerKeyBinding(DinoGunClient.MOUNT_ROAR_KEY);
        HudRenderCallback.EVENT.register(DinoGunClient::renderHud);
        ClientLifecycleEvents.CLIENT_STARTED.register(mc -> DinoMenuBackdrop.wrapOverlayIfNeeded());
        registerBlockRenderLayers();
    }

    private static void registerBlockRenderLayers() {
        var cutoutKinds = java.util.Set.of(
                "sapling", "plant", "aquatic_plant", "leaves",
                "fence_post", "electric_fence", "grate",
                "auto_door", "modern_door", "blast_door", "lab_door",
                "exploration_site", "machine", "chamber", "device"
        );
        var translucentKinds = java.util.Set.of("reinforced_glass", "reinforced_pane", "gate");
        Expansion.CONFIG.blocks().forEach((name, def) -> {
            Block block = BuiltInRegistries.BLOCK.get(DinoWorld.id(name));
            if (translucentKinds.contains(def.kind())) {
                BlockRenderLayerMap.INSTANCE.putBlock(block, RenderType.translucent());
            } else if (cutoutKinds.contains(def.kind())) {
                BlockRenderLayerMap.INSTANCE.putBlock(block, RenderType.cutout());
            }
        });
        BlockRenderLayerMap.INSTANCE.putBlock(DinoRegistry.SPLICER.get(), RenderType.cutout());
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
            if (!DinoConfig.bars()) return;
            List<Component> rows = new ArrayList<>(4);
            if (entity.saddled()) {
                rows.add(Component.translatable("hud.dinoworld.saddled").withColor(0xFFFFD15C));
            }
            if (entity.growth() < 100 || entity.stunted()) {
                int color = entity.stunted() ? 0xFFC880FF : 0xFF55E6FF;
                String prefix = entity.stunted() ? "* MINI " : "^ ";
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
            int fullBright = net.minecraft.client.renderer.LightTexture.FULL_BRIGHT;
            for (Component row : rows) {
                float x = -font.width(row) / 2.0f;
                // Two-pass draw prevents Z-fighting/glyph culling against the dark background box at oblique angles.
                font.drawInBatch(row, x, y, 0x20FFFFFF, false, mat, buffer, Font.DisplayMode.SEE_THROUGH, 0x90101620, fullBright);
                font.drawInBatch(row, x, y, 0xFFFFFFFF, false, mat, buffer, Font.DisplayMode.POLYGON_OFFSET, 0, fullBright);
                y += 10;
            }
            poseStack.popPose();
        }

        private static Component buildBarRow(String labelKey, int value, int barColor, boolean warn) {
            int filled = Math.clamp((value + 5) / 10, 0, 10);
            var c = Component.translatable(labelKey).withColor(0xFFD2DCE8)
                    .append(Component.literal(" [").withColor(0xFF8EA2B8))
                    .append(Component.literal("|".repeat(filled)).withColor(barColor))
                    .append(Component.literal(".".repeat(10 - filled)).withColor(0xFF4F5D6E))
                    .append(Component.literal("] " + value + "%" + (warn ? " !" : "")).withColor(barColor));
            return c;
        }
    }

    // DinoWorld stores geometry and animations directly under their roots.
    // Only textures use GeckoLib's entity subdirectory.
    private abstract static class DinoGeoModel<T extends GeoAnimatable> extends DefaultedGeoModel<T> {
        DinoGeoModel(String path) {
            super(DinoWorld.id(path));
        }

        @Override protected String subtype() { return "entity"; }
        @Override public ResourceLocation buildFormattedModelPath(ResourceLocation id) {
            return id.withPath("geo/" + id.getPath() + ".geo.json");
        }
        @Override public ResourceLocation buildFormattedAnimationPath(ResourceLocation id) {
            return id.withPath("animations/" + id.getPath() + ".animation.json");
        }
    }

    private static final class EraBossRenderer extends GeoEntityRenderer<EraBoss> {
        EraBossRenderer(EntityRendererProvider.Context ctx, String id) {
            super(ctx, new BossModel(id));
            addRenderLayer(new AutoGlowingGeoLayer<>(this));
        }
    }

    private static final class BossModel extends DinoGeoModel<EraBoss> {
        private final ResourceLocation enraged;

        BossModel(String id) {
            super("bosses/" + id);
            enraged = DinoWorld.id("textures/entity/bosses/" + id + "_enraged.png");
        }

        @Override public ResourceLocation getTextureResource(EraBoss boss, GeoRenderer<EraBoss> renderer) {
            return boss.isEnraged() ? enraged : super.getTextureResource(boss, renderer);
        }
    }

    private static final class SculkSovereignRenderer extends GeoEntityRenderer<SculkSovereignBoss> {
        SculkSovereignRenderer(EntityRendererProvider.Context ctx) {
            super(ctx, new SculkSovereignModel());
            addRenderLayer(new AutoGlowingGeoLayer<>(this));
            addRenderLayer(new SovereignBloom.CoreLayer(this));
        }
    }

    private static final class SculkSovereignModel extends DinoGeoModel<SculkSovereignBoss> {
        private static final ResourceLocation EXPOSED = DinoWorld.id("textures/entity/bosses/boss_sculk_sovereign_exposed.png");

        SculkSovereignModel() {
            super("bosses/boss_sculk_sovereign");
        }

        @Override public ResourceLocation getTextureResource(SculkSovereignBoss boss, GeoRenderer<SculkSovereignBoss> renderer) {
            return boss.isCoreExposed() ? EXPOSED : super.getTextureResource(boss, renderer);
        }
    }

    private static final class Model extends DinoGeoModel<Dinosaur> {
        private BakedGeoModel loaded;

        Model(Species species) {
            super(species.id());
            withAltTexture(DinoWorld.id(species.id() + "/" + species.id() + "_male"));
        }

        @Override public ResourceLocation getTextureResource(Dinosaur dinosaur, GeoRenderer<Dinosaur> renderer) {
            String id = dinosaur.species().id();
            return DinoWorld.id("textures/entity/" + id + "/" + id + "_" + dinosaur.skin() + ".png");
        }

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
