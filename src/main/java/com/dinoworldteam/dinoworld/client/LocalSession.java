package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import io.netty.channel.Channel;
import io.netty.channel.local.LocalChannel;
import java.lang.ref.WeakReference;
import java.util.concurrent.TimeUnit;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/** Only the two ends of the integrated player's in-memory connection. */
@EventBusSubscriber(modid = DinoWorld.ID, value = Dist.CLIENT)
public final class LocalSession {
    private static volatile WeakReference<Channel> writer = new WeakReference<>(null);

    private LocalSession() {}

    @SubscribeEvent
    public static void joined(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player && !player.server.isDedicatedServer()) {
            var channel = player.connection.getConnection().channel();
            if (channel instanceof LocalChannel) writer = new WeakReference<>(channel);
        }
    }

    public static void finishWrites(ClientLevel level) {
        var mc = Minecraft.getInstance();
        if (!mc.isSameThread() || mc.level != level || mc.getSingleplayerServer() == null
                || mc.getConnection() == null) return;
        Channel reader = mc.getConnection().getConnection().channel();
        Channel peer = writer.get();
        if (!(reader instanceof LocalChannel) || peer == null || !peer.isActive()
                || !reader.isActive() || peer.eventLoop().inEventLoop()
                || !java.util.Objects.equals(reader.localAddress(),peer.remoteAddress())
                || !java.util.Objects.equals(reader.remoteAddress(),peer.localAddress())) return;

        // Queue the flush and close on the sending event loop, behind writes already
        // accepted by Connection.send. Closing the reader first races LocalChannel.doWrite.
        // Keep vanilla disconnect intact, including its fallback if the writer stalls.
        peer.flush().close().awaitUninterruptibly(500, TimeUnit.MILLISECONDS);
    }
}
