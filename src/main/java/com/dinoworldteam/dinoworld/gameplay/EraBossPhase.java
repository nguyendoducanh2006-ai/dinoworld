package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/** The warning and the hit use the same world positions, even if the target moves. */
final class EraBossPhase {
    static final int WINDUP = 24;
    static final int RECOVERY_TICKS = 6;
    private int meleeReadyAt;
    private static final double RANGE = 16;
    private static final double ICE_RADIUS = 3.25;
    private static final double FIRE_RADIUS = 1.25;
    private final EraBoss boss;
    private final List<Vec3> marks = new ArrayList<>();
    private int remaining;
    private boolean nextSpecial = true;

    EraBossPhase(EraBoss boss) {
        this.boss = boss;
    }

    void applyBonuses() {
        var id = DinoWorld.id("era_enrage");
        var add = AttributeModifier.Operation.ADD_VALUE;
        boss.getAttribute(Attributes.ATTACK_DAMAGE).addOrUpdateTransientModifier(
                new AttributeModifier(id, boss.frost ? 5 : 6, add));
        boss.getAttribute(Attributes.ARMOR).addOrUpdateTransientModifier(
                new AttributeModifier(id, boss.frost ? 12 : 8, add));
        boss.getAttribute(Attributes.MOVEMENT_SPEED).addOrUpdateTransientModifier(
                new AttributeModifier(id, boss.frost ? .10 : .15, AttributeModifier.Operation.ADD_MULTIPLIED_BASE));
    }

    boolean charging() {
        return remaining > 0;
    }

    boolean blocksMelee() {
        return charging() || boss.tickCount < meleeReadyAt;
    }

    private boolean eligible(Player p) {
        return p.isAlive() && !p.isCreative() && !p.isSpectator() && !boss.isAlliedTo(p)
                && boss.distanceToSqr(p) <= RANGE * RANGE && boss.hasLineOfSight(p);
    }

    boolean start(ServerLevel world, Player target) {
        if (!boss.isEnraged() || charging() || !eligible(target)) return false;
        if (!nextSpecial) {
            nextSpecial = true;
            return false;
        }
        nextSpecial = false;
        marks.clear();
        if (boss.frost) {
            marks.add(target.position());
            for (Player p : world.getEntitiesOfClass(Player.class, boss.getBoundingBox().inflate(RANGE), this::eligible)) {
                if (marks.size() == 3) break;
                if (marks.stream().noneMatch(v -> v.closerThan(p.position(), ICE_RADIUS))) marks.add(p.position());
            }
        } else {
            Vec3 aim = target.position().subtract(boss.position()).multiply(1, 0, 1).normalize();
            if (aim.lengthSqr() < .01) aim = Vec3.directionFromRotation(0, boss.getYRot());
            for (int ray = -1; ray <= 1; ray++) {
                var direction = aim.yRot(ray * .49f);
                for (int step = 2; step <= RANGE; step++) {
                    var point = boss.position().add(direction.scale(step));
                    marks.add(new Vec3(point.x, target.getY(), point.z));
                }
            }
        }
        remaining = WINDUP;
        boss.getNavigation().stop();
        boss.playSound(boss.frost ? SoundEvents.GLASS_BREAK : SoundEvents.BLAZE_SHOOT, 2, .6f);
        draw(world, false);
        return true;
    }

    private void draw(ServerLevel world, boolean impact) {
        for (var v : marks) {
            if (boss.frost) {
                for (int j = 0; j < 24; j++) {
                    double a = j * Math.PI / 12;
                    world.sendParticles(ParticleTypes.SNOWFLAKE, v.x + ICE_RADIUS * Math.cos(a), v.y + .3,
                            v.z + ICE_RADIUS * Math.sin(a), impact ? 5 : 1, .04, impact ? 1.2 : .04, .04, .015);
                }
                if (impact) world.sendParticles(ParticleTypes.END_ROD, v.x, v.y + .6, v.z, 55, 1.5, .8, 1.5, .15);
            } else {
                world.sendParticles(impact ? ParticleTypes.FLAME : ParticleTypes.SMALL_FLAME, v.x, v.y + .2,
                        v.z, impact ? 6 : 2, .18, impact ? .75 : .04, .18, .025);
            }
        }
    }

    boolean covers(Vec3 feet) {
        double r = boss.frost ? ICE_RADIUS : FIRE_RADIUS;
        for (var point : marks) {
            double dx = point.x - feet.x, dz = point.z - feet.z;
            if (Math.abs(feet.y - point.y) <= 2 && dx * dx + dz * dz <= r * r) return true;
        }
        return false;
    }

    void advance(ServerLevel world) {
        if (!charging()) return;
        boss.getNavigation().stop();
        if (--remaining == 16) boss.triggerAnim("skill", boss.frost ? "attack_trunk_slam" : "attack_tail_slam");
        if (remaining % 4 == 0) draw(world, remaining == 0);
        if (charging()) return;
        boss.playSound(boss.frost ? SoundEvents.GENERIC_EXPLODE.value() : SoundEvents.RAVAGER_ROAR, 2, .8f);
        // Recovery starts at impact, even if the target dodged or blocked the hit.
        meleeReadyAt = boss.tickCount + RECOVERY_TICKS;
        // Iterate players once so overlapping lanes cannot hit the same player twice.
        for (Player p : world.getEntitiesOfClass(Player.class, boss.getBoundingBox().inflate(RANGE), this::eligible)) {
            if (!covers(p.position()) || !p.hurt(boss.damageSources().mobAttack(boss), boss.frost ? 14 : 16)) continue;
            if (boss.frost) {
                p.setTicksFrozen(Math.max(p.getTicksFrozen(), 200));
                p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 70, 2));
                p.push(0, .65, 0);
                p.hurtMarked = true;
            } else {
                p.igniteForSeconds(3);
            }
        }
        marks.clear();
    }
}
