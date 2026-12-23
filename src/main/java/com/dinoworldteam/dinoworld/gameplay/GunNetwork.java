package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;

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

    public static void register() {
        PayloadTypeRegistry.playC2S().register(GunActionPayload.TYPE, GunActionPayload.STREAM_CODEC);
        ServerPlayNetworking.registerGlobalReceiver(GunActionPayload.TYPE, (payload, ctx) -> {
            ServerPlayer sp = ctx.player();
            ctx.server().execute(() -> {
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
        });
    }

    public static void registerGameplayHooks() {
        AttackEntityCallback.EVENT.register((player, world, hand, entity, hitResult) ->
                player.getMainHandItem().getItem() instanceof TranqItem ? InteractionResult.FAIL : InteractionResult.PASS);
        AttackBlockCallback.EVENT.register((player, world, hand, pos, direction) ->
                player.getMainHandItem().getItem() instanceof TranqItem ? InteractionResult.FAIL : InteractionResult.PASS);
    }
}
