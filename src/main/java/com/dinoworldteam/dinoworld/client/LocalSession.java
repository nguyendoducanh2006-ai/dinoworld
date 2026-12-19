package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.mixin.client.ConnectionAccessor;
import com.dinoworldteam.dinoworld.mixin.client.ServerCommonPacketListenerAccessor;
import io.netty.channel.Channel;
import io.netty.channel.local.LocalChannel;
import java.lang.ref.WeakReference;
import java.util.concurrent.TimeUnit;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.minecraft.network.Connection;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.server.level.ServerPlayer;

/** Only the two ends of the integrated player's in-memory connection. */
public final class LocalSession {
    private static volatile WeakReference<Channel> writer = new WeakReference<>(null);

    private LocalSession() {}

    public static void register() {
        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
            ServerPlayer player = handler.getPlayer();
            if (!server.isDedicatedServer()) {
                Connection conn = ((ServerCommonPacketListenerAccessor) player.connection).dinoworld$getConnection();
                var channel = ((ConnectionAccessor) conn).dinoworld$getChannel();
                if (channel instanceof LocalChannel) writer = new WeakReference<>(channel);
            }
        });
    }

    public static void finishWrites(ClientLevel level) {
        var mc = Minecraft.getInstance();
        if (!mc.isSameThread() || mc.level != level || mc.getSingleplayerServer() == null
                || mc.getConnection() == null) return;
        Channel reader = ((ConnectionAccessor) mc.getConnection().getConnection()).dinoworld$getChannel();
        Channel peer = writer.get();
        if (!(reader instanceof LocalChannel) || peer == null || !peer.isActive()
                || !reader.isActive() || peer.eventLoop().inEventLoop()
                || !java.util.Objects.equals(reader.localAddress(), peer.remoteAddress())
                || !java.util.Objects.equals(reader.remoteAddress(), peer.localAddress())) return;

        peer.flush().close().awaitUninterruptibly(500, TimeUnit.MILLISECONDS);
    }
}
