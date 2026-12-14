package com.dinoworldteam.dinoworld.test;

import com.dinoworldteam.dinoworld.validation.TeleportValidation;
import com.mojang.brigadier.CommandDispatcher;
import java.util.HashSet;
import java.util.List;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("dinoworld")
@PrefixGameTestTemplate(false)
public final class RuntimeGameTests {
    @GameTest(template = "empty")
    public static void teleportPathsAndAmbiguityDiagnostics(GameTestHelper test) {
        var server = test.getLevel().getServer();
        var live = server.getCommands().getDispatcher();
        for (String command : List.of("teleport 0 0 0", "teleport Player", "teleport @s 0 0 0",
                "teleport Player Other", "tp @s 0.1 -0.5 .9")) {
            var parsed = live.parse(command, server.createCommandSourceStack());
            test.assertTrue(!parsed.getReader().canRead() && parsed.getContext().getLastChild().getCommand() != null,
                    "Incomplete parse of " + command);
        }

        // A separate dispatcher with two executable branches accepting the same input.
        var fixture = new CommandDispatcher<CommandSourceStack>();
        var root = fixture.register(Commands.literal("teleport")
                .then(Commands.argument("destination", EntityArgument.entity()).executes(ctx -> 1))
                .then(Commands.argument("targets", EntityArgument.entities()).executes(ctx -> 2)));
        var conflicts = new HashSet<String>();
        var validator = new TeleportValidation(fixture, (p, a, b, examples) -> conflicts.addAll(examples));
        fixture.findAmbiguities(validator);
        test.assertTrue(conflicts.contains("Player"), "Genuine overlapping command paths must still be reported");
        conflicts.clear();
        validator.ambiguous(root, root.getChild("destination"), root.getChild("targets"), List.of("0 0 0"));
        test.assertTrue(conflicts.isEmpty(), "Unconsumed suffix must not count as a complete command");
        test.succeed();
    }
}
