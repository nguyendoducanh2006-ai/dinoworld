package com.dinoworldteam.dinoworld.validation;

import com.mojang.brigadier.AmbiguityConsumer;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.StringReader;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.tree.ArgumentCommandNode;
import com.mojang.brigadier.tree.CommandNode;
import com.mojang.logging.LogUtils;
import java.util.Collection;
import java.util.LinkedHashSet;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.coordinates.Vec3Argument;

/** Refine the development bootstrap check without changing the live command tree. */
public final class TeleportValidation implements AmbiguityConsumer<CommandSourceStack> {
    private final CommandNode<CommandSourceStack> teleport;
    private final AmbiguityConsumer<CommandSourceStack> diagnostics;
    private int checked, conflicts;

    public TeleportValidation(CommandDispatcher<CommandSourceStack> dispatcher,
                              AmbiguityConsumer<CommandSourceStack> diagnostics) {
        this.teleport = dispatcher.getRoot().getChild("teleport");
        this.diagnostics = diagnostics;
    }

    @Override
    public void ambiguous(CommandNode<CommandSourceStack> parent, CommandNode<CommandSourceStack> left,
                          CommandNode<CommandSourceStack> right, Collection<String> examples) {
        if (teleport == null || (parent != teleport && parent != teleport.getChild("targets"))
                || !supported(left) || !supported(right)) {
            diagnostics.ambiguous(parent, left, right, examples);
            return;
        }
        var overlapping = new LinkedHashSet<String>();
        for (String input : examples) {
            // Brigadier accepts a matching prefix followed by a space. Check if
            // both branches actually consume the suffix and reach a command.
            checked++;
            if (complete(left, input) && complete(right, input)) overlapping.add(input);
        }
        conflicts += overlapping.size();
        if (!overlapping.isEmpty()) diagnostics.ambiguous(parent, left, right, overlapping);
    }

    private static boolean supported(CommandNode<CommandSourceStack> node) {
        return node instanceof ArgumentCommandNode<?, ?> arg && node.getRedirect() == null
                && (arg.getType() instanceof EntityArgument || arg.getType() instanceof Vec3Argument);
    }

    private static boolean complete(CommandNode<CommandSourceStack> node, String input) {
        // Preserve diagnostics for any path that needs an unknown parser or redirect.
        if (!(node instanceof ArgumentCommandNode<?, ?> argument) || !supported(node)) return true;
        var reader = new StringReader(input);
        try {
            argument.getType().parse(reader);
        } catch (CommandSyntaxException invalid) {
            return false;
        }
        if (!reader.canRead()) return node.getCommand() != null;
        if (reader.getCursor() == 0 || reader.peek() != ' ') return false;
        reader.skipWhitespace();
        for (var child : node.getChildren()) {
            if (complete(child, reader.getRemaining())) return true;
        }
        return false;
    }

    public void report() {
        LogUtils.getLogger().info("Validated {} teleport argument examples, {} complete path conflicts", checked, conflicts);
    }
}
