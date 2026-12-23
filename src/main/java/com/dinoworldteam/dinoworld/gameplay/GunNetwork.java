package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.handling.IPayloadContext;

public final class GunNetwork {
    public static final byte ACTION_FIRE = 0;
    public static final byte ACTION_RELOAD = 1;
    public static final byte ACTION_MOUNT_ATTACK = 2;
    public static final byte ACTION_MOUNT_ROAR = 3;

    public record GunActionPayload(byte action, boolean aiming) implements CustomPacketPayload {
        public static final Type<GunActionPayload> TYPE = new Type<>(DinoWorld.id("gun_action"));
        public static final StreamCodec<RegistryFriendlyByteBuf, GunActionPayload> STREAM_CODEC = StreamCodec.composite(
                ByteBufCodecs.BYTE, GunActionPayload::action,
                ByteBufCodecs.BOOL, GunActionPayload::aiming,
                GunActionPayload::new
        );

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    public static void register(RegisterPayloadHandlersEvent event) {
        event.registrar("1").playToServer(GunActionPayload.TYPE, GunActionPayload.STREAM_CODEC, GunNetwork::handle);
    }

    public static void registerGameplayHooks() {
        NeoForge.EVENT_BUS.addListener((AttackEntityEvent e) -> {
            if (e.getEntity().getMainHandItem().getItem() instanceof TranqItem) {
                e.setCanceled(true);
            }
        });
        NeoForge.EVENT_BUS.addListener((PlayerInteractEvent.LeftClickBlock e) -> {
            if (e.getEntity().getMainHandItem().getItem() instanceof TranqItem) {
                e.setCanceled(true);
            }
        });
    }

    private static void handle(GunActionPayload payload, IPayloadContext ctx) {
        ctx.enqueueWork(() -> {
            if (!(ctx.player() instanceof ServerPlayer sp)) return;
            if (payload.action() == ACTION_FIRE) {
                TranqItem.tryFire(sp, InteractionHand.MAIN_HAND, payload.aiming());
            } else if (payload.action() == ACTION_RELOAD) {
                TranqItem.startReload(sp, InteractionHand.MAIN_HAND);
            } else if (payload.action() == ACTION_MOUNT_ATTACK
                    && sp.getVehicle() instanceof com.dinoworldteam.dinoworld.entity.Dinosaur mount) {
                mount.performMountedAttack(sp);
            } else if (payload.action() == ACTION_MOUNT_ROAR
                    && sp.getVehicle() instanceof com.dinoworldteam.dinoworld.entity.Dinosaur mount) {
                mount.performMountedRoar(sp);
            }
        });
    }
}
