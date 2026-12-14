package com.dinoworldteam.dinoworld.test;

import com.mojang.authlib.GameProfile;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.world.level.GameType;

/** Connected test players for menus, ownership checks and cross-dimension travel. */
public final class GameTestPlayers {
    private GameTestPlayers() {}

    public static ServerPlayer creative(GameTestHelper test) {
        return join(test, GameType.CREATIVE);
    }

    public static ServerPlayer join(GameTestHelper test, GameType mode) {
        var level = test.getLevel();
        var server = level.getServer();
        var id = UUID.randomUUID();
        var profile = new GameProfile(id, "DWTest_" + id.toString().substring(0, 8));
        var cookie = CommonListenerCookie.createInitial(profile, false);
        var player = new ServerPlayer(server, level, profile, cookie.clientInformation());

        // Use the server's login path with an in-memory channel. A plain Player
        // cannot receive menu packets or change dimensions through these tests.
        var connection = new Connection(PacketFlow.SERVERBOUND);
        new EmbeddedChannel(connection);
        server.getPlayerList().placeNewPlayer(connection, player, cookie);
        player.setGameMode(mode);
        test.assertTrue(server.getPlayerList().getPlayer(id) == player && player.serverLevel() == level
                && player.gameMode.getGameModeForPlayer() == mode && connection.isConnected(),
                "Failed to connect test player in " + mode);
        return player;
    }
}
