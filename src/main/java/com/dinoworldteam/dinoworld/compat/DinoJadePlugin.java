package com.dinoworldteam.dinoworld.compat;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.gameplay.Care;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import snownee.jade.api.EntityAccessor;
import snownee.jade.api.IEntityComponentProvider;
import snownee.jade.api.IServerDataProvider;
import snownee.jade.api.ITooltip;
import snownee.jade.api.IWailaClientRegistration;
import snownee.jade.api.IWailaCommonRegistration;
import snownee.jade.api.IWailaPlugin;
import snownee.jade.api.WailaPlugin;
import snownee.jade.api.config.IPluginConfig;

/**
 * Optional Jade HUD plugin for DinoWorld. Discovered by Jade only; never referenced by common classes.
 * Displays Tier, Gender, Growth, Hunger/Thirst, Friendliness, Behavior Mode, Owner, and Sedation/Torpor.
 */
@WailaPlugin
public final class DinoJadePlugin implements IWailaPlugin {
    public static final ResourceLocation DINO_INFO = DinoWorld.id("dino_info");

    @Override
    public void register(IWailaCommonRegistration registration) {
        registration.registerEntityDataProvider(DinoServerData.INSTANCE, Dinosaur.class);
    }

    @Override
    public void registerClient(IWailaClientRegistration registration) {
        registration.registerEntityComponent(DinoClientProvider.INSTANCE, Dinosaur.class);
    }

    private enum DinoServerData implements IServerDataProvider<EntityAccessor> {
        INSTANCE;

        @Override
        public void appendServerData(CompoundTag data, EntityAccessor accessor) {
            if (!(accessor.getEntity() instanceof Dinosaur d)) return;
            data.putInt("dw_tier", Care.tier(d));
            data.putBoolean("dw_female", d.female());
            data.putBoolean("dw_rare_morph", d.rareMorph());
            String variant = com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.getVariant(d);
            if (!com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.VARIANT_NORMAL.equals(variant)) {
                data.putString("dw_variant", variant);
            }
            data.putInt("dw_growth", d.growth());
            data.putBoolean("dw_stunted", d.stunted());
            data.putInt("dw_hunger", Care.stat(d, "Hunger"));
            data.putInt("dw_thirst", Care.stat(d, "Thirst"));
            data.putInt("dw_bond", d.friendliness());
            data.putInt("dw_mode", d.behaviorMode().ordinal());
            var pData = com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d);
            data.putInt("dw_sedation", pData.getInt("Sedation"));
            data.putInt("dw_torpor", pData.getInt("Torpor"));
            UUID ownerId = d.owner();
            if (ownerId != null && accessor.getLevel() instanceof ServerLevel sl) {
                var online = sl.getServer().getPlayerList().getPlayer(ownerId);
                String name = online != null ? online.getGameProfile().getName()
                        : sl.getServer().getProfileCache().get(ownerId).map(p -> p.getName()).orElse(ownerId.toString().substring(0, 8));
                data.putString("dw_owner", name);
            }
        }

        @Override
        public ResourceLocation getUid() {
            return DINO_INFO;
        }
    }

    private enum DinoClientProvider implements IEntityComponentProvider {
        INSTANCE;

        @Override
        public void appendTooltip(ITooltip tooltip, EntityAccessor accessor, IPluginConfig config) {
            CompoundTag data = accessor.getServerData();
            if (!data.contains("dw_tier")) return;
            int tier = data.getInt("dw_tier");
            String sex = data.getBoolean("dw_female") ? "♀" : "♂";
            int growth = data.getInt("dw_growth");
            boolean stunted = data.getBoolean("dw_stunted");
            Component growthComp = stunted
                    ? Component.translatable("jade.dinoworld.growth_stunted", growth)
                    : (growth >= 100
                        ? Component.translatable("jade.dinoworld.adult")
                        : Component.translatable("jade.dinoworld.growth", growth));
            tooltip.add(Component.translatable("jade.dinoworld.header", tier, sex, growthComp)
                    .withStyle(ChatFormatting.GOLD));
            if (data.contains("dw_variant") || data.getBoolean("dw_rare_morph")) {
                if (data.contains("dw_variant")) {
                    tooltip.add(Component.translatable("jade.dinoworld.variant",
                            Component.translatable("survey.dinoworld." + data.getString("dw_variant")))
                            .withStyle(ChatFormatting.LIGHT_PURPLE));
                } else {
                    tooltip.add(Component.translatable("jade.dinoworld.rare_morph")
                            .withStyle(ChatFormatting.LIGHT_PURPLE));
                }
            }

            int hunger = data.getInt("dw_hunger");
            int thirst = data.getInt("dw_thirst");
            ChatFormatting needsColor = Math.min(hunger, thirst) < 40 ? ChatFormatting.RED : ChatFormatting.GREEN;
            tooltip.add(Component.translatable("jade.dinoworld.needs", hunger, thirst).withStyle(needsColor));

            int bond = data.getInt("dw_bond");
            Dinosaur.BehaviorMode mode = Dinosaur.BehaviorMode.byId(data.getInt("dw_mode"));
            if (data.contains("dw_owner")) {
                tooltip.add(Component.translatable("jade.dinoworld.tamed_status",
                        data.getString("dw_owner"), bond, Component.translatable(mode.langKey()))
                        .withStyle(ChatFormatting.AQUA));
            } else {
                tooltip.add(Component.translatable("jade.dinoworld.wild_bond", bond)
                        .withStyle(ChatFormatting.GRAY));
            }

            int sedation = data.getInt("dw_sedation");
            int torpor = data.getInt("dw_torpor");
            if (sedation > 0) {
                tooltip.add(Component.translatable("jade.dinoworld.sedated", (int) Math.ceil(sedation / 20.0))
                        .withStyle(ChatFormatting.LIGHT_PURPLE));
            } else if (torpor > 0) {
                tooltip.add(Component.translatable("jade.dinoworld.torpor", torpor)
                        .withStyle(ChatFormatting.YELLOW));
            }
        }

        @Override
        public ResourceLocation getUid() {
            return DINO_INFO;
        }
    }
}
