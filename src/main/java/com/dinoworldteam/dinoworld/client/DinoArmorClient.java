package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.Model;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.extensions.common.IClientItemExtensions;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;

/**
 * Custom 3D sculpted humanoid armor models (128x64 UV layout) for Dino-Hide,
 * Mammoth-Fur, Primordial Scarab, and Abyssal Scale armor sets.
 */
@EventBusSubscriber(modid = DinoWorld.ID, value = Dist.CLIENT, bus = EventBusSubscriber.Bus.MOD)
public final class DinoArmorClient {
    private enum ArmorStyle {
        DINO_HIDE,
        MAMMOTH_FUR,
        SCARAB,
        ABYSSAL_SCALE
    }

    public static final ModelLayerLocation DINO_HIDE_LAYER =
            new ModelLayerLocation(DinoWorld.id("dino_hide_armor"), "main");
    public static final ModelLayerLocation MAMMOTH_FUR_LAYER =
            new ModelLayerLocation(DinoWorld.id("mammoth_fur_armor"), "main");
    public static final ModelLayerLocation SCARAB_LAYER =
            new ModelLayerLocation(DinoWorld.id("scarab_armor"), "main");
    public static final ModelLayerLocation ABYSSAL_SCALE_LAYER =
            new ModelLayerLocation(DinoWorld.id("abyssal_scale_armor"), "main");

    private static final java.util.EnumMap<ArmorStyle, SculptedArmorModel> MODELS =
            new java.util.EnumMap<>(ArmorStyle.class);

    private DinoArmorClient() {}

    @SubscribeEvent
    public static void registerLayerDefinitions(EntityRenderersEvent.RegisterLayerDefinitions event) {
        event.registerLayerDefinition(DINO_HIDE_LAYER, DinoArmorClient::createDinoHideLayer);
        event.registerLayerDefinition(MAMMOTH_FUR_LAYER, DinoArmorClient::createMammothFurLayer);
        event.registerLayerDefinition(SCARAB_LAYER, DinoArmorClient::createScarabLayer);
        event.registerLayerDefinition(ABYSSAL_SCALE_LAYER, DinoArmorClient::createAbyssalScaleLayer);
    }

    @SubscribeEvent
    public static void addLayers(EntityRenderersEvent.AddLayers event) {
        var set = event.getEntityModels();
        MODELS.put(ArmorStyle.DINO_HIDE, new SculptedArmorModel(set.bakeLayer(DINO_HIDE_LAYER)));
        MODELS.put(ArmorStyle.MAMMOTH_FUR, new SculptedArmorModel(set.bakeLayer(MAMMOTH_FUR_LAYER)));
        MODELS.put(ArmorStyle.SCARAB, new SculptedArmorModel(set.bakeLayer(SCARAB_LAYER)));
        MODELS.put(ArmorStyle.ABYSSAL_SCALE, new SculptedArmorModel(set.bakeLayer(ABYSSAL_SCALE_LAYER)));
    }

    @SubscribeEvent
    public static void registerClientExtensions(RegisterClientExtensionsEvent event) {
        registerArmorSet(event, ArmorStyle.DINO_HIDE,
                "dino_hide_helmet", "dino_hide_chestplate", "dino_hide_leggings", "dino_hide_boots");
        registerArmorSet(event, ArmorStyle.MAMMOTH_FUR,
                "mammoth_fur_helmet", "mammoth_fur_chestplate", "mammoth_fur_leggings", "mammoth_fur_boots");
        registerArmorSet(event, ArmorStyle.SCARAB,
                "scarab_helmet", "scarab_chestplate", "scarab_leggings", "scarab_boots");
        registerArmorSet(event, ArmorStyle.ABYSSAL_SCALE,
                "abyssal_scale_helmet", "abyssal_scale_chestplate", "abyssal_scale_leggings", "abyssal_scale_boots");
    }

    private static void registerArmorSet(RegisterClientExtensionsEvent event, ArmorStyle style, String... itemIds) {
        IClientItemExtensions ext = createArmorExtensions(style);
        for (String id : itemIds) {
            event.registerItem(ext, Expansion.item(id));
        }
    }

    private static IClientItemExtensions createArmorExtensions(ArmorStyle style) {
        return new IClientItemExtensions() {
            @Override
            public HumanoidModel<?> getHumanoidArmorModel(LivingEntity livingEntity, ItemStack itemStack,
                                                          EquipmentSlot equipmentSlot, HumanoidModel<?> original) {
                SculptedArmorModel model = getOrBakeModel(style);
                model.applySlotVisibility(equipmentSlot);
                return model;
            }

            @Override
            public void setupModelAnimations(LivingEntity livingEntity, ItemStack itemStack,
                                             EquipmentSlot equipmentSlot, Model model,
                                             float limbSwing, float limbSwingAmount, float partialTick,
                                             float ageInTicks, float netHeadYaw, float headPitch) {
                if (model instanceof SculptedArmorModel armorModel) {
                    armorModel.applySlotVisibility(equipmentSlot);
                }
            }
        };
    }

    private static SculptedArmorModel getOrBakeModel(ArmorStyle style) {
        SculptedArmorModel existing = MODELS.get(style);
        if (existing != null) {
            return existing;
        }
        ModelLayerLocation layer = switch (style) {
            case DINO_HIDE -> DINO_HIDE_LAYER;
            case MAMMOTH_FUR -> MAMMOTH_FUR_LAYER;
            case SCARAB -> SCARAB_LAYER;
            case ABYSSAL_SCALE -> ABYSSAL_SCALE_LAYER;
        };
        SculptedArmorModel baked = new SculptedArmorModel(Minecraft.getInstance().getEntityModels().bakeLayer(layer));
        MODELS.put(style, baked);
        return baked;
    }

    /**
     * Builds the shared 128x64 biped base mesh where chest, legging, and boot
     * sub-groups are cleanly separated on body and legs for per-slot visibility.
     */
    private static MeshDefinition createBaseArmorMesh(float headDeform, float hatDeform) {
        MeshDefinition mesh = HumanoidModel.createMesh(CubeDeformation.NONE, 0.0F);
        PartDefinition root = mesh.getRoot();

        root.addOrReplaceChild("head",
                CubeListBuilder.create()
                        .texOffs(0, 0)
                        .addBox(-4.0F, -8.0F, -4.0F, 8.0F, 8.0F, 8.0F, new CubeDeformation(headDeform)),
                PartPose.ZERO);

        root.addOrReplaceChild("hat",
                CubeListBuilder.create()
                        .texOffs(32, 0)
                        .addBox(-4.0F, -8.0F, -4.0F, 8.0F, 8.0F, 8.0F, new CubeDeformation(hatDeform)),
                PartPose.ZERO);

        root.addOrReplaceChild("body", CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild("right_arm", CubeListBuilder.create(), PartPose.offset(-5.0F, 2.0F, 0.0F));
        root.addOrReplaceChild("left_arm", CubeListBuilder.create(), PartPose.offset(5.0F, 2.0F, 0.0F));
        root.addOrReplaceChild("right_leg", CubeListBuilder.create(), PartPose.offset(-1.9F, 12.0F, 0.0F));
        root.addOrReplaceChild("left_leg", CubeListBuilder.create(), PartPose.offset(1.9F, 12.0F, 0.0F));
        return mesh;
    }

    // -------------------------------------------------------------------------
    // 1. Dino-Hide 3D Armor (T-Rex fang snout + dorsal osteoderm spines + claws)
    // -------------------------------------------------------------------------

    public static LayerDefinition createDinoHideLayer() {
        MeshDefinition mesh = createBaseArmorMesh(0.65F, 0.90F);
        PartDefinition root = mesh.getRoot();

        // --- Helmet: Sculpted T-Rex upper snout, angled brows, 8 white fangs, lower jaw cheek guards ---
        PartDefinition head = root.getChild("head");

        PartDefinition snout = head.addOrReplaceChild("snout",
                CubeListBuilder.create()
                        // Upper snout jutting forward z=-4..-10, y=-8..-5 (UV 64,0..96,11)
                        .texOffs(64, 0)
                        .addBox(-3.5F, -8.5F, -9.5F, 7.0F, 3.0F, 6.0F, new CubeDeformation(0.15F))
                        // Stepped nasal ridge / tip jutting to z=-10.5
                        .texOffs(64, 0)
                        .addBox(-2.5F, -9.0F, -10.5F, 5.0F, 2.0F, 4.0F)
                        // Cranial crest along top of helmet (UV 96,0..128,22)
                        .texOffs(96, 0)
                        .addBox(-1.5F, -9.8F, -6.0F, 3.0F, 2.0F, 9.0F),
                PartPose.ZERO);

        // Angled golden/amber brow ridges over the eye sockets (UV 64,11..96,16)
        head.addOrReplaceChild("right_brow",
                CubeListBuilder.create()
                        .texOffs(64, 11)
                        .addBox(-2.2F, -1.0F, -2.0F, 4.0F, 1.0F, 3.0F, new CubeDeformation(0.10F)),
                PartPose.offsetAndRotation(-2.6F, -5.7F, -4.8F, 0.08F, -0.14F, -0.22F));

        head.addOrReplaceChild("left_brow",
                CubeListBuilder.create()
                        .texOffs(78, 11)
                        .addBox(-1.8F, -1.0F, -2.0F, 4.0F, 1.0F, 3.0F, new CubeDeformation(0.10F)),
                PartPose.offsetAndRotation(2.6F, -5.7F, -4.8F, 0.08F, 0.14F, 0.22F));

        // 8 downward-pointing 3D white fangs along upper jaw rim + 2 lower jaw fangs (UV 64,16..84,32)
        snout.addOrReplaceChild("fangs",
                CubeListBuilder.create()
                        // Front canine & incisor row (z=-9.5..-8.2)
                        .texOffs(64, 16).addBox(-3.3F, -5.5F, -9.2F, 1.0F, 3.0F, 1.0F)
                        .texOffs(68, 16).addBox(-1.6F, -5.5F, -9.5F, 1.0F, 2.0F, 1.0F)
                        .texOffs(72, 16).addBox(0.6F, -5.5F, -9.5F, 1.0F, 2.0F, 1.0F)
                        .texOffs(76, 16).addBox(2.3F, -5.5F, -9.2F, 1.0F, 3.0F, 1.0F)
                        // Lateral upper jaw fangs framing the face opening
                        .texOffs(64, 21).addBox(-3.6F, -5.5F, -7.2F, 1.0F, 2.0F, 1.0F)
                        .texOffs(68, 21).addBox(-3.6F, -5.5F, -5.2F, 1.0F, 2.0F, 1.0F)
                        .texOffs(72, 21).addBox(2.6F, -5.5F, -7.2F, 1.0F, 2.0F, 1.0F)
                        .texOffs(76, 21).addBox(2.6F, -5.5F, -5.2F, 1.0F, 2.0F, 1.0F)
                        // Upward-pointing lower jaw corner teeth
                        .texOffs(64, 25).addBox(-2.8F, -2.6F, -6.9F, 1.0F, 2.0F, 1.0F)
                        .texOffs(68, 25).addBox(1.8F, -2.6F, -6.9F, 1.0F, 2.0F, 1.0F),
                PartPose.ZERO);

        // Lower jaw cheek guards framing the chin (UV 64,0..96,11)
        head.addOrReplaceChild("jaw_guards",
                CubeListBuilder.create()
                        .texOffs(64, 0).addBox(-4.8F, -3.5F, -6.8F, 2.0F, 4.0F, 6.0F)
                        .texOffs(78, 0).addBox(2.8F, -3.5F, -6.8F, 2.0F, 4.0F, 6.0F)
                        .texOffs(64, 0).addBox(-3.5F, -1.2F, -7.2F, 7.0F, 2.0F, 3.0F),
                PartPose.ZERO);

        // --- Chestplate Body: base scaly chest + 4 staggered dorsal osteoderm spines ---
        PartDefinition body = root.getChild("body");
        PartDefinition chestPlate = body.addOrReplaceChild("chest_plate",
                CubeListBuilder.create()
                        .texOffs(16, 16)
                        .addBox(-4.0F, 0.0F, -2.0F, 8.0F, 12.0F, 4.0F, new CubeDeformation(0.85F))
                        // Armored chest sternum plate & scale collar (UV 96,22..128,32)
                        .texOffs(96, 22)
                        .addBox(-3.0F, 1.5F, -3.4F, 6.0F, 6.0F, 1.0F)
                        .texOffs(96, 22)
                        .addBox(-4.5F, -0.6F, -2.6F, 9.0F, 2.0F, 5.0F),
                PartPose.ZERO);

        // 4 staggered dorsal osteoderm spines running down the back (UV 96,0..128,22)
        chestPlate.addOrReplaceChild("spine_1",
                CubeListBuilder.create().texOffs(96, 0).addBox(-1.0F, -1.5F, 0.0F, 2.0F, 3.0F, 4.0F),
                PartPose.offsetAndRotation(0.45F, 1.2F, 2.6F, -0.38F, 0.0F, 0.08F));
        chestPlate.addOrReplaceChild("spine_2",
                CubeListBuilder.create().texOffs(108, 0).addBox(-1.0F, -1.5F, 0.0F, 2.0F, 3.0F, 4.0F),
                PartPose.offsetAndRotation(-0.45F, 3.8F, 2.6F, -0.30F, 0.0F, -0.08F));
        chestPlate.addOrReplaceChild("spine_3",
                CubeListBuilder.create().texOffs(96, 8).addBox(-1.0F, -1.5F, 0.0F, 2.0F, 3.0F, 3.0F),
                PartPose.offsetAndRotation(0.45F, 6.4F, 2.6F, -0.24F, 0.0F, 0.08F));
        chestPlate.addOrReplaceChild("spine_4",
                CubeListBuilder.create().texOffs(108, 8).addBox(-1.0F, -1.0F, 0.0F, 2.0F, 2.0F, 3.0F),
                PartPose.offsetAndRotation(-0.45F, 9.0F, 2.6F, -0.18F, 0.0F, -0.08F));

        body.addOrReplaceChild("legs_waist",
                CubeListBuilder.create()
                        .texOffs(96, 22)
                        .addBox(-4.0F, 9.0F, -2.0F, 8.0F, 3.0F, 4.0F, new CubeDeformation(0.65F)),
                PartPose.ZERO);

        // --- Arms: Spiked multi-plate shoulder pauldrons + wrist claw guards ---
        PartDefinition rightArm = root.getChild("right_arm");
        rightArm.addOrReplaceChild("sleeve",
                CubeListBuilder.create()
                        .texOffs(40, 16)
                        .addBox(-3.0F, -2.0F, -2.0F, 4.0F, 12.0F, 4.0F, new CubeDeformation(0.75F))
                        // Wrist claw bracer & fin (UV 0,50..32,64)
                        .texOffs(0, 50)
                        .addBox(-3.5F, 5.5F, -2.5F, 5.0F, 4.0F, 5.0F)
                        .texOffs(20, 50)
                        .addBox(-4.2F, 6.2F, -1.0F, 1.0F, 3.0F, 3.0F),
                PartPose.ZERO);
        rightArm.addOrReplaceChild("pauldron",
                CubeListBuilder.create()
                        .texOffs(0, 32).addBox(-2.8F, -1.6F, -2.8F, 5.0F, 4.0F, 6.0F)
                        .texOffs(0, 40).addBox(-2.6F, 2.0F, -2.5F, 4.0F, 3.0F, 5.0F)
                        .texOffs(22, 32).addBox(-3.5F, -3.2F, -1.0F, 2.0F, 2.0F, 2.0F)
                        .texOffs(22, 37).addBox(-4.0F, -0.5F, -0.5F, 2.0F, 2.0F, 2.0F),
                PartPose.offsetAndRotation(-1.5F, -1.5F, 0.0F, 0.0F, 0.0F, -0.18F));

        PartDefinition leftArm = root.getChild("left_arm");
        leftArm.addOrReplaceChild("sleeve",
                CubeListBuilder.create()
                        .texOffs(40, 16).mirror()
                        .addBox(-1.0F, -2.0F, -2.0F, 4.0F, 12.0F, 4.0F, new CubeDeformation(0.75F))
                        .texOffs(0, 50).mirror()
                        .addBox(-1.5F, 5.5F, -2.5F, 5.0F, 4.0F, 5.0F)
                        .texOffs(20, 50).mirror()
                        .addBox(3.2F, 6.2F, -1.0F, 1.0F, 3.0F, 3.0F),
                PartPose.ZERO);
        leftArm.addOrReplaceChild("pauldron",
                CubeListBuilder.create()
                        .texOffs(0, 32).mirror().addBox(-2.2F, -1.6F, -2.8F, 5.0F, 4.0F, 6.0F)
                        .texOffs(0, 40).mirror().addBox(-1.4F, 2.0F, -2.5F, 4.0F, 3.0F, 5.0F)
                        .texOffs(22, 32).mirror().addBox(1.5F, -3.2F, -1.0F, 2.0F, 2.0F, 2.0F)
                        .texOffs(22, 37).mirror().addBox(2.0F, -0.5F, -0.5F, 2.0F, 2.0F, 2.0F),
                PartPose.offsetAndRotation(1.5F, -1.5F, 0.0F, 0.0F, 0.0F, 0.18F));

        // --- Legs & Boots: Layered thigh scale plates + knee ridges + 3-claw reptile boot toes ---
        PartDefinition rightLeg = root.getChild("right_leg");
        rightLeg.addOrReplaceChild("greaves",
                CubeListBuilder.create()
                        .texOffs(0, 16).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 10.0F, 4.0F, new CubeDeformation(0.45F))
                        // Layered thigh scale plates & knee ridge (UV 32,32..64,50)
                        .texOffs(32, 32).addBox(-2.8F, 0.8F, -2.4F, 5.0F, 3.0F, 5.0F)
                        .texOffs(32, 40).addBox(-2.7F, 3.6F, -2.3F, 5.0F, 3.0F, 5.0F)
                        .texOffs(52, 32).addBox(-1.6F, 5.4F, -3.2F, 3.0F, 3.0F, 2.0F),
                PartPose.ZERO);
        rightLeg.addOrReplaceChild("boots",
                CubeListBuilder.create()
                        .texOffs(0, 16).addBox(-2.0F, 6.0F, -2.0F, 4.0F, 6.0F, 4.0F, new CubeDeformation(0.80F))
                        // Boot toe cap & protruding 3-claw reptile toes z=-2..-4.9 (UV 32,50..64,64)
                        .texOffs(32, 50).addBox(-2.5F, 9.6F, -3.2F, 5.0F, 3.0F, 6.0F)
                        .texOffs(54, 50).addBox(-2.2F, 10.6F, -4.6F, 1.0F, 2.0F, 2.0F)
                        .texOffs(54, 54).addBox(-0.5F, 10.4F, -4.9F, 1.0F, 2.0F, 2.0F)
                        .texOffs(54, 58).addBox(1.2F, 10.6F, -4.6F, 1.0F, 2.0F, 2.0F),
                PartPose.ZERO);

        PartDefinition leftLeg = root.getChild("left_leg");
        leftLeg.addOrReplaceChild("greaves",
                CubeListBuilder.create()
                        .texOffs(0, 16).mirror().addBox(-2.0F, 0.0F, -2.0F, 4.0F, 10.0F, 4.0F, new CubeDeformation(0.45F))
                        .texOffs(32, 32).mirror().addBox(-2.2F, 0.8F, -2.4F, 5.0F, 3.0F, 5.0F)
                        .texOffs(32, 40).mirror().addBox(-2.3F, 3.6F, -2.3F, 5.0F, 3.0F, 5.0F)
                        .texOffs(52, 32).mirror().addBox(-1.4F, 5.4F, -3.2F, 3.0F, 3.0F, 2.0F),
                PartPose.ZERO);
        leftLeg.addOrReplaceChild("boots",
                CubeListBuilder.create()
                        .texOffs(0, 16).mirror().addBox(-2.0F, 6.0F, -2.0F, 4.0F, 6.0F, 4.0F, new CubeDeformation(0.80F))
                        .texOffs(32, 50).mirror().addBox(-2.5F, 9.6F, -3.2F, 5.0F, 3.0F, 6.0F)
                        .texOffs(54, 50).mirror().addBox(-2.2F, 10.6F, -4.6F, 1.0F, 2.0F, 2.0F)
                        .texOffs(54, 54).mirror().addBox(-0.5F, 10.4F, -4.9F, 1.0F, 2.0F, 2.0F)
                        .texOffs(54, 58).mirror().addBox(1.2F, 10.6F, -4.6F, 1.0F, 2.0F, 2.0F),
                PartPose.ZERO);

        return LayerDefinition.create(mesh, 128, 64);
    }

    // -------------------------------------------------------------------------
    // 2. Mammoth-Fur 3D Armor (Shaggy hood + twin 4-segment curved ivory tusks)
    // -------------------------------------------------------------------------

    public static LayerDefinition createMammothFurLayer() {
        MeshDefinition mesh = createBaseArmorMesh(0.85F, 1.15F);
        PartDefinition root = mesh.getRoot();

        // --- Helmet: Shaggy mammoth fur hood, high crest, ear flaps, twin 4-segment curved tusks ---
        PartDefinition head = root.getChild("head");

        head.addOrReplaceChild("fur_crest",
                CubeListBuilder.create()
                        // Thick shaggy crown & top crest (UV 64,0..96,11)
                        .texOffs(64, 0).addBox(-3.5F, -10.5F, -4.0F, 7.0F, 2.0F, 7.0F)
                        .texOffs(64, 0).addBox(-2.0F, -11.6F, -2.5F, 4.0F, 2.0F, 5.0F)
                        // Cream brow fleece ruff (UV 64,11..96,16)
                        .texOffs(64, 11).addBox(-4.5F, -8.8F, -5.6F, 9.0F, 2.0F, 2.0F),
                PartPose.ZERO);

        // Flaring fur ear/cheek flaps
        head.addOrReplaceChild("right_ear_flap",
                CubeListBuilder.create()
                        .texOffs(64, 0).addBox(-1.5F, -1.5F, -3.0F, 2.0F, 5.0F, 6.0F)
                        .texOffs(64, 11).addBox(-1.8F, 2.6F, -2.2F, 2.0F, 1.0F, 4.0F),
                PartPose.offsetAndRotation(-4.8F, -5.0F, -0.5F, 0.0F, 0.0F, 0.24F));

        head.addOrReplaceChild("left_ear_flap",
                CubeListBuilder.create()
                        .texOffs(80, 0).addBox(-0.5F, -1.5F, -3.0F, 2.0F, 5.0F, 6.0F)
                        .texOffs(78, 11).addBox(-0.2F, 2.6F, -2.2F, 2.0F, 1.0F, 4.0F),
                PartPose.offsetAndRotation(4.8F, -5.0F, -0.5F, 0.0F, 0.0F, -0.24F));

        // Twin 4-segment curved ivory tusks with bronze base collars
        buildCurvedTusk(head, "right_tusk", -4.2F, 1.0F);
        buildCurvedTusk(head, "left_tusk", 4.2F, -1.0F);

        // --- Chestplate Body: heavy shaggy fur mantle/cape collar + bone/bronze clasps ---
        PartDefinition body = root.getChild("body");
        PartDefinition chestPlate = body.addOrReplaceChild("chest_plate",
                CubeListBuilder.create()
                        .texOffs(16, 16)
                        .addBox(-4.0F, 0.0F, -2.0F, 8.0F, 12.0F, 4.0F, new CubeDeformation(0.95F))
                        // Heavy fur shoulder mantle & front scarf collar (UV 96,0..128,22)
                        .texOffs(96, 0).addBox(-5.5F, -1.2F, 0.5F, 11.0F, 5.0F, 4.0F)
                        .texOffs(96, 0).addBox(-5.0F, -1.0F, -3.5F, 10.0F, 3.0F, 4.0F)
                        // Bone & bronze chest clasps (UV 96,22..128,32)
                        .texOffs(96, 22).addBox(-3.5F, 1.8F, -4.0F, 7.0F, 2.0F, 1.0F)
                        .texOffs(112, 22).addBox(-1.5F, 1.2F, -4.4F, 3.0F, 3.0F, 1.0F)
                        .texOffs(96, 26).addBox(-2.0F, 8.5F, -3.6F, 4.0F, 2.0F, 1.0F),
                PartPose.ZERO);

        // Draped shaggy back cape hanging down the back
        chestPlate.addOrReplaceChild("fur_cape",
                CubeListBuilder.create()
                        .texOffs(96, 9).addBox(-4.5F, 0.0F, -0.8F, 9.0F, 8.0F, 2.0F),
                PartPose.offsetAndRotation(0.0F, 3.2F, 2.8F, 0.12F, 0.0F, 0.0F));

        body.addOrReplaceChild("legs_waist",
                CubeListBuilder.create()
                        .texOffs(96, 22)
                        .addBox(-4.0F, 9.0F, -2.0F, 8.0F, 3.0F, 4.0F, new CubeDeformation(0.70F)),
                PartPose.ZERO);

        // --- Arms: Bulky fur-trimmed pauldrons & bone bracers ---
        PartDefinition rightArm = root.getChild("right_arm");
        rightArm.addOrReplaceChild("sleeve",
                CubeListBuilder.create()
                        .texOffs(40, 16)
                        .addBox(-3.0F, -2.0F, -2.0F, 4.0F, 12.0F, 4.0F, new CubeDeformation(0.85F))
                        // Bulky fur pauldrons (UV 0,32..32,50)
                        .texOffs(0, 32).addBox(-4.2F, -3.0F, -2.8F, 6.0F, 5.0F, 6.0F)
                        .texOffs(0, 43).addBox(-4.0F, 1.8F, -2.6F, 5.0F, 2.0F, 5.0F)
                        // Bone bracers (UV 0,50..32,64)
                        .texOffs(0, 50).addBox(-3.6F, 5.8F, -2.6F, 5.0F, 4.0F, 5.0F)
                        .texOffs(20, 50).addBox(-4.2F, 6.3F, -1.5F, 1.0F, 3.0F, 3.0F),
                PartPose.ZERO);

        PartDefinition leftArm = root.getChild("left_arm");
        leftArm.addOrReplaceChild("sleeve",
                CubeListBuilder.create()
                        .texOffs(40, 16).mirror()
                        .addBox(-1.0F, -2.0F, -2.0F, 4.0F, 12.0F, 4.0F, new CubeDeformation(0.85F))
                        .texOffs(0, 32).mirror().addBox(-1.8F, -3.0F, -2.8F, 6.0F, 5.0F, 6.0F)
                        .texOffs(0, 43).mirror().addBox(-1.0F, 1.8F, -2.6F, 5.0F, 2.0F, 5.0F)
                        .texOffs(0, 50).mirror().addBox(-1.4F, 5.8F, -2.6F, 5.0F, 4.0F, 5.0F)
                        .texOffs(20, 50).mirror().addBox(3.2F, 6.3F, -1.5F, 1.0F, 3.0F, 3.0F),
                PartPose.ZERO);

        // --- Legs & Boots: Winter fur-lined greaves + heavy wide white-trimmed snow boots ---
        PartDefinition rightLeg = root.getChild("right_leg");
        rightLeg.addOrReplaceChild("greaves",
                CubeListBuilder.create()
                        .texOffs(0, 16).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 10.0F, 4.0F, new CubeDeformation(0.55F))
                        .texOffs(32, 32).addBox(-2.8F, 1.0F, -2.5F, 5.0F, 4.0F, 5.0F)
                        .texOffs(32, 41).addBox(-2.6F, 5.0F, -2.8F, 5.0F, 3.0F, 5.0F),
                PartPose.ZERO);
        rightLeg.addOrReplaceChild("boots",
                CubeListBuilder.create()
                        .texOffs(0, 16).addBox(-2.0F, 6.0F, -2.0F, 4.0F, 6.0F, 4.0F, new CubeDeformation(0.90F))
                        // Plush fleece cuff & wide snow-boot sole (UV 32,50..64,64)
                        .texOffs(32, 50).addBox(-3.0F, 6.2F, -3.0F, 6.0F, 2.0F, 6.0F)
                        .texOffs(32, 54).addBox(-3.0F, 9.5F, -3.8F, 6.0F, 3.0F, 7.0F),
                PartPose.ZERO);

        PartDefinition leftLeg = root.getChild("left_leg");
        leftLeg.addOrReplaceChild("greaves",
                CubeListBuilder.create()
                        .texOffs(0, 16).mirror().addBox(-2.0F, 0.0F, -2.0F, 4.0F, 10.0F, 4.0F, new CubeDeformation(0.55F))
                        .texOffs(32, 32).mirror().addBox(-2.2F, 1.0F, -2.5F, 5.0F, 4.0F, 5.0F)
                        .texOffs(32, 41).mirror().addBox(-2.4F, 5.0F, -2.8F, 5.0F, 3.0F, 5.0F),
                PartPose.ZERO);
        leftLeg.addOrReplaceChild("boots",
                CubeListBuilder.create()
                        .texOffs(0, 16).mirror().addBox(-2.0F, 6.0F, -2.0F, 4.0F, 6.0F, 4.0F, new CubeDeformation(0.90F))
                        .texOffs(32, 50).mirror().addBox(-3.0F, 6.2F, -3.0F, 6.0F, 2.0F, 6.0F)
                        .texOffs(32, 54).mirror().addBox(-3.0F, 9.5F, -3.8F, 6.0F, 3.0F, 7.0F),
                PartPose.ZERO);

        return LayerDefinition.create(mesh, 128, 64);
    }

    /**
     * Attaches a bronze base collar and 4 articulated ivory tusk segments that curve
     * forward, outward, and sweep boldly upward in front of the helmet.
     *
     * @param yawSign +1.0F for right tusk (-X outward), -1.0F for left tusk (+X outward)
     */
    private static void buildCurvedTusk(PartDefinition head, String name, float offsetX, float yawSign) {
        PartDefinition collar = head.addOrReplaceChild(name + "_collar",
                CubeListBuilder.create()
                        .texOffs(84, 16)
                        .addBox(-1.0F, -1.0F, -2.0F, 2.0F, 2.0F, 2.0F, new CubeDeformation(0.25F)),
                PartPose.offsetAndRotation(offsetX, -2.4F, -4.4F, 0.18F, 0.28F * yawSign, 0.0F));

        PartDefinition seg1 = collar.addOrReplaceChild(name + "_seg1",
                CubeListBuilder.create()
                        .texOffs(64, 16)
                        .addBox(-1.0F, -1.0F, -3.0F, 2.0F, 2.0F, 3.0F),
                PartPose.offset(0.0F, 0.0F, -1.6F));

        PartDefinition seg2 = seg1.addOrReplaceChild(name + "_seg2",
                CubeListBuilder.create()
                        .texOffs(64, 21)
                        .addBox(-1.0F, -1.0F, -3.0F, 2.0F, 2.0F, 3.0F, new CubeDeformation(-0.12F)),
                PartPose.offsetAndRotation(0.0F, 0.0F, -2.7F, -0.42F, -0.10F * yawSign, 0.0F));

        PartDefinition seg3 = seg2.addOrReplaceChild(name + "_seg3",
                CubeListBuilder.create()
                        .texOffs(64, 26)
                        .addBox(-1.0F, -1.0F, -3.0F, 2.0F, 2.0F, 3.0F, new CubeDeformation(-0.24F)),
                PartPose.offsetAndRotation(0.0F, 0.0F, -2.6F, -0.48F, -0.18F * yawSign, 0.0F));

        seg3.addOrReplaceChild(name + "_seg4",
                CubeListBuilder.create()
                        .texOffs(74, 16)
                        .addBox(-0.5F, -0.5F, -2.0F, 1.0F, 1.0F, 2.0F),
                PartPose.offsetAndRotation(0.0F, 0.0F, -2.4F, -0.45F, -0.18F * yawSign, 0.0F));
    }

    // -------------------------------------------------------------------------
    // Endgame sets use the same atlas layout as the editable Blockbench models.
    public static LayerDefinition createScarabLayer() {
        MeshDefinition mesh = endgameMesh();
        SovereignArmorGeometry.scarab(mesh.getRoot());
        return LayerDefinition.create(mesh, 128, 64);
    }

    public static LayerDefinition createAbyssalScaleLayer() {
        MeshDefinition mesh = endgameMesh();
        SovereignArmorGeometry.abyssal(mesh.getRoot());
        return LayerDefinition.create(mesh, 128, 64);
    }

    private static MeshDefinition endgameMesh() {
        MeshDefinition mesh = createBaseArmorMesh(0, 0);
        mesh.getRoot().addOrReplaceChild("head", CubeListBuilder.create(), PartPose.ZERO);
        mesh.getRoot().addOrReplaceChild("hat", CubeListBuilder.create(), PartPose.ZERO);
        return mesh;
    }

    /**
     * Humanoid armor model with per-slot visibility synchronization for chest,
     * waist/greaves, and boot sub-parts.
     */
    private static final class SculptedArmorModel extends HumanoidModel<LivingEntity> {
        private final ModelPart chestPlate;
        private final ModelPart legsWaist;
        private final ModelPart rightGreaves;
        private final ModelPart leftGreaves;
        private final ModelPart rightBoots;
        private final ModelPart leftBoots;

        SculptedArmorModel(ModelPart root) {
            super(root);
            this.chestPlate = this.body.getChild("chest_plate");
            this.legsWaist = this.body.getChild("legs_waist");
            this.rightGreaves = this.rightLeg.getChild("greaves");
            this.leftGreaves = this.leftLeg.getChild("greaves");
            this.rightBoots = this.rightLeg.getChild("boots");
            this.leftBoots = this.leftLeg.getChild("boots");
        }

        @Override
        public void renderToBuffer(PoseStack pose, VertexConsumer buffer, int light, int overlay, int color) {
            // Only the endgame helmet and chestplate have independently lit inlays.
            ModelPart piece = head.visible ? head : body.visible && chestPlate.visible ? chestPlate : null;
            if (piece == null || !piece.hasChild("light")) {
                super.renderToBuffer(pose, buffer, light, overlay, color);
                return;
            }

            ModelPart inlay = piece.getChild("light");
            ModelPart shell = piece.getChild("shell");
            boolean left = leftArm.visible;
            boolean right = rightArm.visible;
            try {
                inlay.visible = false;
                super.renderToBuffer(pose, buffer, light, overlay, color);
                // Reuse the humanoid transforms, including baby scale and crouch,
                // without drawing opaque surfaces twice or lighting the arms.
                inlay.visible = true;
                shell.visible = leftArm.visible = rightArm.visible = false;
                boolean scarab = this == MODELS.get(ArmorStyle.SCARAB);
                pose.pushPose();
                body.translateAndRotate(pose);
                org.joml.Matrix4f toBody = new org.joml.Matrix4f(pose.last().pose()).invert();
                pose.popPose();
                VertexConsumer lit = SovereignBloom.inlay(buffer, scarab, head.visible, toBody);
                super.renderToBuffer(pose, lit, LightTexture.FULL_BRIGHT, overlay, color);
            } finally {
                inlay.visible = shell.visible = true;
                leftArm.visible = left;
                rightArm.visible = right;
            }
        }

        void applySlotVisibility(EquipmentSlot slot) {
            this.setAllVisible(false);
            this.head.visible = slot == EquipmentSlot.HEAD;
            this.hat.visible = slot == EquipmentSlot.HEAD;
            this.body.visible = slot == EquipmentSlot.CHEST || slot == EquipmentSlot.LEGS;
            this.rightArm.visible = slot == EquipmentSlot.CHEST;
            this.leftArm.visible = slot == EquipmentSlot.CHEST;
            this.rightLeg.visible = slot == EquipmentSlot.LEGS || slot == EquipmentSlot.FEET;
            this.leftLeg.visible = slot == EquipmentSlot.LEGS || slot == EquipmentSlot.FEET;

            this.chestPlate.visible = slot == EquipmentSlot.CHEST;
            this.legsWaist.visible = slot == EquipmentSlot.LEGS;
            this.rightGreaves.visible = slot == EquipmentSlot.LEGS;
            this.leftGreaves.visible = slot == EquipmentSlot.LEGS;
            this.rightBoots.visible = slot == EquipmentSlot.FEET;
            this.leftBoots.visible = slot == EquipmentSlot.FEET;
        }
    }
}
