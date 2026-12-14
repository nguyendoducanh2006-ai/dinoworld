package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.test.GameTestPlayers;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("dinoworld")
@PrefixGameTestTemplate(false)
public class EraBossGameTests {
    @GameTest(template = "empty")
    public static void tyrantRupture(GameTestHelper t) {
        check(t, false);
    }

    @GameTest(template = "empty")
    public static void mammothGlacialBurst(GameTestHelper t) {
        check(t, true);
    }

    private static void check(GameTestHelper t, boolean ice) {
        var world = t.getLevel();
        var type = ice ? TimeTravel.ALPHA.get() : TimeTravel.TYRANT.get();
        var boss = type.create(world);
        var base = Vec3.atCenterOf(t.absolutePos(new BlockPos(2, 12, 2)));
        boss.setPos(base);
        boss.setNoAi(true);
        boss.setNoGravity(true);
        var player = GameTestPlayers.join(t, GameType.SURVIVAL);
        player.setNoGravity(true);
        player.setPos(base.add(0, 0, 8));
        // Advance the normal 60-tick join protection through ServerPlayer.tick().
        // Advancing only the GameTest clock leaves the simulated player protected.
        for (int i = 0; i < 61; i++) player.tick();
        verify(t, boss, player, base);
    }

    private static void verify(GameTestHelper t, EraBoss boss, ServerPlayer player, Vec3 base) {
        var world = t.getLevel();
        boolean ice = boss.frost;
        var type = ice ? TimeTravel.ALPHA.get() : TimeTravel.TYRANT.get();
        player.setPos(base.add(0, 0, 8));
        var cast = new EraBossPhase(boss);
        try {
            boss.setHealth(201);
            boss.tick();
            t.assertTrue(!boss.isEnraged() && !cast.start(world, player), "Phase one cannot cast the new skill");
            boss.setHealth(200);
            boss.tick();
            t.assertTrue(boss.isEnraged(), "Half HP must trigger without an AI target");
            t.assertTrue(boss.getAttributeValue(Attributes.ARMOR) == (ice ? 12 : 8), "Armor bonus");
            t.assertTrue(boss.getAttributeValue(Attributes.ATTACK_DAMAGE) == (ice ? 22 : 27), "Melee bonus");
            boss.heal(50);
            var saved = new CompoundTag();
            boss.saveWithoutId(saved);
            var copy = type.create(world);
            copy.load(saved);
            t.assertTrue(copy.isEnraged() && copy.getHealth() == 250 && copy.getAttributeValue(Attributes.ATTACK_DAMAGE)
                    == boss.getAttributeValue(Attributes.ATTACK_DAMAGE), "Save and reload must preserve phase without stacking");
            copy.discard();
            t.assertTrue(cast.start(world, player), "Begin telegraph");
            t.assertTrue(cast.covers(player.position()) && !cast.covers(base.add(8, 0, 0)), "Safe flank");
            t.assertTrue(cast.covers(base.add(0, 0, 14)) != ice, "Fire lanes extend past target, ice stays local");
            float hp = player.getHealth();
            for (int i = 1; i < EraBossPhase.WINDUP; i++) cast.advance(world);
            t.assertTrue(player.getHealth() == hp, "Warning must be harmless");
            cast.advance(world);
            t.assertTrue(player.getHealth() == hp - (ice ? 14 : 16), "Unexpected health after impact: " + player.getHealth());
            t.assertTrue(ice ? player.getTicksFrozen() >= 200 && player.hasEffect(net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN)
                    : player.isOnFire(), "Missing secondary effect");
            checkRecovery(t, boss, cast);
            t.assertTrue(!cast.start(world, player), "Alternate with a regular skill");
            t.assertTrue(cast.start(world, player), "Next special");
            player.setPos(base.add(8, 0, 0));
            player.invulnerableTime = 0;
            hp = player.getHealth();
            for (int i = 0; i < EraBossPhase.WINDUP; i++) cast.advance(world);
            t.assertTrue(player.getHealth() == hp, "Stepping out of the marks avoids damage");
            checkRecovery(t, boss, cast);
        } finally {
            player.connection.disconnect(net.minecraft.network.chat.Component.literal("Test complete"));
            boss.discard();
        }
        t.succeed();
    }

    private static void checkRecovery(GameTestHelper t, EraBoss boss, EraBossPhase cast) {
        for (int tick = 0; tick < 6; tick++) {
            t.assertTrue(!cast.charging() && cast.blocksMelee(), "Expected post-impact recovery at tick " + tick);
            t.getLevel().tickNonPassenger(boss);
        }
        t.assertTrue(!cast.blocksMelee(), "Melee should unlock six ticks after impact");
    }
}
