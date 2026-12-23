package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundOpenBookPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;

public final class FieldScannerItem extends Item {
    private static final String[] COMPASS_KEYS = {"n", "ne", "e", "se", "s", "sw", "w", "nw"};

    public FieldScannerItem() {
        super(new Properties().stacksTo(1));
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        var stack = player.getItemInHand(hand);
        if (!(player instanceof ServerPlayer sp) || !(level instanceof ServerLevel sl)) {
            return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
        }

        if (sp.isShiftKeyDown()) {
            openExpeditionLog(sl, sp, hand, stack);
            return InteractionResultHolder.sidedSuccess(stack, false);
        }

        // 48-block Bio-Radar Pulse + Glowing highlight (up to 8 nearest prehistoric creatures/bosses)
        AABB box = sp.getBoundingBox().inflate(48.0);
        List<LivingEntity> targets = new ArrayList<>();
        targets.addAll(sl.getEntitiesOfClass(Dinosaur.class, box, e -> e.isAlive() && !e.museum()));
        targets.addAll(sl.getEntitiesOfClass(EraBoss.class, box, LivingEntity::isAlive));
        targets.sort(Comparator.comparingDouble(e -> e.distanceToSqr(sp)));

        sl.playSound(null, sp.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 0.9f, 1.35f);
        sp.getCooldowns().addCooldown(this, 30);

        if (targets.isEmpty()) {
            sp.displayClientMessage(Component.translatable("scan.dinoworld.radar_empty"), true);
            return InteractionResultHolder.sidedSuccess(stack, false);
        }

        int lit = Math.min(8, targets.size());
        for (int i = 0; i < lit; i++) {
            targets.get(i).addEffect(new MobEffectInstance(MobEffects.GLOWING, 120, 0, false, false));
        }

        LivingEntity nearest = targets.getFirst();
        int dist = Math.max(1, (int) Math.round(Math.sqrt(nearest.distanceToSqr(sp))));
        Component dir = compassComponent(nearest.getX() - sp.getX(), nearest.getZ() - sp.getZ());
        String key = nearest instanceof EraBoss ? "scan.dinoworld.radar_boss" : "scan.dinoworld.radar_found";
        sp.displayClientMessage(Component.translatable(key, targets.size(), nearest.getName(), dist, dir), true);
        return InteractionResultHolder.sidedSuccess(stack, false);
    }

    private static Component compassComponent(double dx, double dz) {
        double deg = Math.toDegrees(Math.atan2(dx, -dz));
        int idx = ((int) Math.round(((deg % 360.0) + 360.0) % 360.0 / 45.0)) % 8;
        return Component.translatable("scan.dinoworld.dir." + COMPASS_KEYS[idx]);
    }

    private static void openExpeditionLog(ServerLevel sl, ServerPlayer sp, InteractionHand hand, ItemStack stack) {
        var saved = com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(sp).getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);
        int loreCount = 0;
        int tamedCount = 0;
        for (var e : DinoRegistry.ENTRIES) {
            String id = e.species().id();
            if (saved.getBoolean("dw_lore_" + id)) loreCount++;
            if (saved.getBoolean("dw_tamed_" + id)) tamedCount++;
        }

        List<Dinosaur> ownedNear = sl.getEntitiesOfClass(
                Dinosaur.class,
                sp.getBoundingBox().inflate(64.0),
                d -> d.isAlive() && d.owner() != null && sp.getUUID().equals(d.owner()));
        ownedNear.sort(Comparator.comparingDouble(d -> d.distanceToSqr(sp)));

        Component petAlert;
        if (ownedNear.isEmpty()) {
            petAlert = Component.translatable("scan.dinoworld.log_no_pets");
        } else {
            Dinosaur alertTarget = ownedNear.stream().filter(Care::distressed).findFirst().orElse(ownedNear.getFirst());
            String alertKey = Care.distressed(alertTarget) ? "scan.dinoworld.log_pet_alert" : "scan.dinoworld.log_pet_ok";
            petAlert = Component.translatable(alertKey, alertTarget.getName(),
                    alertTarget.getBlockX(), alertTarget.getBlockY(), alertTarget.getBlockZ(),
                    Care.stat(alertTarget, "Hunger"), Care.stat(alertTarget, "Thirst"));
        }

        Component page1 = Component.translatable("scan.dinoworld.log_summary",
                loreCount, DinoRegistry.ENTRIES.size(), tamedCount, ownedNear.size(), petAlert);

        // Page 2: Up to 6 nearest contacts within 48m
        List<LivingEntity> contacts = new ArrayList<>();
        contacts.addAll(sl.getEntitiesOfClass(Dinosaur.class, sp.getBoundingBox().inflate(48.0), e -> e.isAlive() && !e.museum()));
        contacts.addAll(sl.getEntitiesOfClass(EraBoss.class, sp.getBoundingBox().inflate(48.0), LivingEntity::isAlive));
        contacts.sort(Comparator.comparingDouble(e -> e.distanceToSqr(sp)));

        StringBuilder radarLines = new StringBuilder();
        int shown = Math.min(6, contacts.size());
        for (int i = 0; i < shown; i++) {
            LivingEntity ent = contacts.get(i);
            int d = Math.max(1, (int) Math.round(Math.sqrt(ent.distanceToSqr(sp))));
            String tag;
            if (ent instanceof EraBoss) {
                tag = "[BOSS]";
            } else if (ent instanceof Dinosaur dino) {
                tag = "[T" + Care.tier(dino) + (Care.asleep(dino) ? " Zzz" : dino.owner() != null ? " *" : "") + "]";
            } else {
                tag = "";
            }
            radarLines.append("- ").append(ent.getName().getString()).append(" ")
                    .append(tag).append(" (").append(d).append("m)\n");
        }
        Component page2 = Component.translatable("scan.dinoworld.log_contacts",
                contacts.size(),
                radarLines.isEmpty() ? Component.translatable("scan.dinoworld.log_none_near") : Component.literal(radarLines.toString()));

        // Page 3: Current Dimension & Biome
        var dimKey = sl.dimension().location();
        Component dimName = Component.translatable(
                dimKey.equals(DinoWorld.id("dinosaur_era")) ? "scan.dinoworld.era_dino"
                        : dimKey.equals(DinoWorld.id("ice_age_era")) ? "scan.dinoworld.era_ice"
                                : "scan.dinoworld.era_overworld");
        var biomeKey = sl.getBiome(sp.blockPosition()).unwrapKey().map(k -> k.location()).orElse(dimKey);
        Component biomeName = biomeKey.getNamespace().equals(DinoWorld.ID)
                ? Component.translatable("biome.dinoworld." + biomeKey.getPath())
                : Component.literal(biomeKey.getPath().replace('_', ' '));
        Component page3 = Component.translatable("scan.dinoworld.log_region", dimName, biomeName);

        int discovered = WildVariantsAndScanner.discoveredCount(sp);
        int totalSpecies = DinoRegistry.ENTRIES.size();
        int pct = totalSpecies > 0 ? Math.min(100, (discovered * 100) / totalSpecies) : 0;
        int nextGoal = WildVariantsAndScanner.nextMilestone(discovered);
        Component milestoneLine = discovered >= totalSpecies
                ? Component.translatable("scan.dinoworld.collection_complete")
                : Component.translatable("scan.dinoworld.collection_next", nextGoal, Math.max(0, nextGoal - discovered));
        Component page4 = Component.translatable("scan.dinoworld.log_collection",
                discovered, totalSpecies, pct, loreCount, totalSpecies, tamedCount, totalSpecies, milestoneLine);

        stack.set(DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(
                Filterable.passThrough("Field Log"),
                "DinoWorld",
                0,
                List.of(Filterable.passThrough(page1), Filterable.passThrough(page2),
                        Filterable.passThrough(page3), Filterable.passThrough(page4)),
                true));
        sp.containerMenu.broadcastChanges();
        sp.connection.send(new ClientboundOpenBookPacket(hand));
        Expansion.award(sp, "scan");
    }

    public static void scanBoss(EraBoss boss, ServerPlayer sp, InteractionHand hand) {
        Component era = Component.translatable(boss.frost ? "scan.dinoworld.era_ice" : "scan.dinoworld.era_dino");
        Component phase = Component.translatable(boss.isEnraged() ? "scan.dinoworld.boss_enraged" : "scan.dinoworld.boss_normal");
        Component page1 = Component.translatable("scan.dinoworld.boss_dossier",
                boss.getName(), (int) Math.ceil(boss.getHealth()), (int) boss.getMaxHealth(), phase, era);
        Component page2 = Component.translatable(boss.frost ? "scan.dinoworld.boss_tips_alpha" : "scan.dinoworld.boss_tips_tyrant");

        var stack = sp.getItemInHand(hand);
        stack.set(DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(
                Filterable.passThrough("Boss Dossier"),
                "DinoWorld",
                0,
                List.of(Filterable.passThrough(page1), Filterable.passThrough(page2)),
                true));
        sp.containerMenu.broadcastChanges();
        sp.connection.send(new ClientboundOpenBookPacket(hand));
        Expansion.award(sp, "scan");
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("tooltip.dinoworld.scanner_1").withStyle(ChatFormatting.AQUA));
        tooltip.add(Component.translatable("tooltip.dinoworld.scanner_2").withStyle(ChatFormatting.GRAY));
    }
}
