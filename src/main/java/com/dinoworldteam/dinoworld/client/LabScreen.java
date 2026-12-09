package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.gameplay.FoodRules;
import com.dinoworldteam.dinoworld.gameplay.LabMenu;
import com.dinoworldteam.dinoworld.gameplay.LabStorage;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

public final class LabScreen extends AbstractContainerScreen<LabMenu> {
    private Button igniteBtn;

    public LabScreen(LabMenu menu, Inventory inv, Component title) {
        super(menu, inv, title);
        this.imageWidth = 176;
        this.imageHeight = 166;
        this.inventoryLabelX = 8;
        this.inventoryLabelY = 73;
    }

    @Override
    protected void init() {
        super.init();
        if (menu.machine.equals("time_machine")) {
            igniteBtn = Button.builder(Component.translatable("gui.dinoworld.ignite"), b -> {
                if (minecraft != null && minecraft.gameMode != null) {
                    minecraft.gameMode.handleInventoryButtonClick(menu.containerId, 0);
                }
            }).bounds(leftPos + 54, topPos + 46, 112, 18).build();
            addRenderableWidget(igniteBtn);
            updateButtons();
        } else {
            igniteBtn = null;
        }
    }

    @Override
    protected void containerTick() {
        super.containerTick();
        updateButtons();
    }

    private void updateButtons() {
        if (igniteBtn != null) {
            int st = menu.statusCode();
            igniteBtn.active = st == 1 || st == 2;
        }
    }

    private int accentColor() {
        return switch (menu.machine) {
            case "dna_analyzer" -> 0xFF28D6ED;
            case "archaeology_analyzer" -> 0xFFF2A649;
            case "egg_incubator" -> 0xFFFF8C32;
            case "hybrid_splicing_chamber" -> 0xFFC06BFF;
            case "food_synthesizer" -> 0xFF56D975;
            case "feeder" -> 0xFFE3A854;
            case "time_machine" -> 0xFFF2C94C;
            default -> 0xFF7FA6C7;
        };
    }

    private int headerShade() {
        return switch (menu.machine) {
            case "dna_analyzer" -> 0xFF0E4757;
            case "archaeology_analyzer" -> 0xFF573614;
            case "egg_incubator" -> 0xFF5C2B0E;
            case "hybrid_splicing_chamber" -> 0xFF3E1C61;
            case "food_synthesizer" -> 0xFF174A25;
            case "feeder" -> 0xFF4D361A;
            case "time_machine" -> 0xFF232C66;
            default -> 0xFF253240;
        };
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        updateButtons();
        super.render(g, mouseX, mouseY, partialTick);
        renderTooltip(g, mouseX, mouseY);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        String trimmedTitle = font.plainSubstrByWidth(title.getString(), imageWidth - 26);
        g.drawString(font, trimmedTitle, 8, 5, 0xFFF4F8FC, false);
        g.drawString(font, playerInventoryTitle, inventoryLabelX, inventoryLabelY, 0xFF9FB0C2, false);
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int x = leftPos;
        int y = topPos;
        int accent = accentColor();
        int header = headerShade();

        // Outer metallic bevel chassis
        g.fill(x - 1, y - 1, x + imageWidth + 1, y + imageHeight + 1, 0xFF0E1318);
        g.fill(x, y, x + imageWidth, y + imageHeight, 0xFF26303B);
        g.fill(x + 1, y + 1, x + imageWidth - 1, y + 2, 0xFF435366);
        g.fill(x + 1, y + 1, x + 2, y + imageHeight - 1, 0xFF3A4859);

        // Header bar with themed accent strip
        g.fill(x + 2, y + 2, x + imageWidth - 2, y + 16, header);
        g.fill(x + 2, y + 16, x + imageWidth - 2, y + 17, accent);
        g.fill(x + imageWidth - 14, y + 5, x + imageWidth - 6, y + 13, accent);

        // Upper working bay inset
        g.fill(x + 5, y + 19, x + imageWidth - 5, y + 71, 0xFF171E26);
        g.fill(x + 6, y + 20, x + imageWidth - 6, y + 70, 0xFF1C252F);

        // Lower player inventory housing
        g.fill(x + 5, y + 81, x + imageWidth - 5, y + 161, 0xFF1D252E);

        // Draw recessed frame behind every menu slot
        for (int i = 0; i < menu.slots.size(); i++) {
            Slot s = menu.slots.get(i);
            boolean output = isOutputSlot(i);
            drawSlotBox(g, x + s.x - 1, y + s.y - 1, output ? accent : 0xFF475769);
        }

        // Machine-specific widgets & telemetry
        switch (menu.machine) {
            case "dna_analyzer" -> renderDnaAnalyzer(g, x, y, accent);
            case "archaeology_analyzer" -> renderArchaeology(g, x, y, accent);
            case "egg_incubator" -> renderIncubator(g, x, y, accent);
            case "hybrid_splicing_chamber" -> renderHybridChamber(g, x, y, accent);
            case "food_synthesizer" -> renderFoodSynthesizer(g, x, y, accent);
            case "feeder" -> renderFeeder(g, x, y);
            case "time_machine" -> renderTimeMachine(g, x, y, accent);
            default -> {
            }
        }
    }

    private boolean isOutputSlot(int index) {
        if (index >= menu.machineSlots()) return false;
        return switch (menu.machine) {
            case "dna_analyzer", "food_synthesizer" -> index == 2;
            case "archaeology_analyzer" -> index == 1 || index == 2;
            case "hybrid_splicing_chamber" -> index == 3;
            default -> false;
        };
    }

    private static void drawSlotBox(GuiGraphics g, int sx, int sy, int highlightColor) {
        g.fill(sx, sy, sx + 18, sy + 18, 0xFF0C1014);
        g.fill(sx + 1, sy + 1, sx + 17, sy + 17, 0xFF2B3540);
        g.fill(sx + 17, sy + 1, sx + 18, sy + 18, highlightColor);
        g.fill(sx + 1, sy + 17, sx + 18, sy + 18, highlightColor);
    }

    private void drawMicro(GuiGraphics g, String text, int x, int y, int color, boolean centered) {
        var pose = g.pose();
        pose.pushPose();
        pose.scale(0.75f, 0.75f, 1.0f);
        int sx = Math.round(x / 0.75f);
        int sy = Math.round(y / 0.75f);
        if (centered) {
            g.drawCenteredString(font, text, sx, sy, color);
        } else {
            g.drawString(font, text, sx, sy, color, false);
        }
        pose.popPose();
    }

    private void drawProgressBar(GuiGraphics g, int x, int y, int w, int h, int progress, int max, int fillColor) {
        g.fill(x, y, x + w, y + h, 0xFF0C1116);
        g.fill(x + 1, y + 1, x + w - 1, y + h - 1, 0xFF232F3B);
        if (max > 0 && progress > 0) {
            int filled = Math.clamp((w - 2) * progress / max, 1, w - 2);
            g.fill(x + 1, y + 1, x + 1 + filled, y + h - 1, fillColor);
            g.fill(x + 1, y + 1, x + 1 + filled, y + 2, 0x60FFFFFF);
        }
    }

    private void renderDnaAnalyzer(GuiGraphics g, int x, int y, int accent) {
        // Pipes from slot 0 (36,26) and slot 1 (36,52) into bar at x=62..112 -> slot 2 (124,39)
        g.fill(x + 54, y + 33, x + 62, y + 35, 0xFF3F5266);
        g.fill(x + 54, y + 59, x + 62, y + 61, 0xFF3F5266);
        g.fill(x + 60, y + 33, x + 62, y + 61, 0xFF3F5266);

        int prog = menu.progress();
        int max = menu.maxProgress();
        drawProgressBar(g, x + 64, y + 42, 50, 10, prog, max, accent);
        // Subtle DNA base-pair rung dividers inside the progress bar
        for (int dx = 6; dx < 48; dx += 8) {
            g.fill(x + 64 + dx, y + 43, x + 64 + dx + 1, y + 51, 0x550C1116);
        }
        g.fill(x + 114, y + 46, x + 122, y + 48, prog > 0 ? accent : 0xFF3F5266);

        drawMicro(g, Component.translatable("gui.dinoworld.slot.sample").getString(), x + 20, y + 31, 0xFF9FB4C7, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.egg").getString(), x + 20, y + 57, 0xFF9FB4C7, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.output").getString(), x + 132, y + 59, accent, true);

        int st = menu.statusCode();
        int pct = max > 0 ? Math.min(100, 100 * prog / max) : 0;
        String status = st == 5
                ? Component.translatable("gui.dinoworld.status.failed").getString()
                : st == 3
                        ? Component.translatable("gui.dinoworld.status.output_full").getString()
                        : prog > 0
                                ? Component.translatable("gui.dinoworld.status.extracting", pct).getString()
                                : Component.translatable("gui.dinoworld.status.ready_dna").getString();
        drawMicro(g, status, x + 116, y + 24, (st == 3 || st == 5) ? 0xFFFF6E6E : 0xFFB8D4E6, true);
    }

    private void renderArchaeology(GuiGraphics g, int x, int y, int accent) {
        int prog = menu.progress();
        int max = menu.maxProgress();
        drawProgressBar(g, x + 62, y + 42, 46, 10, prog, max, accent);
        for (int dx = 5; dx < 44; dx += 6) {
            g.fill(x + 62 + dx, y + 42, x + 62 + dx + 1, y + 52, 0x7710141A);
        }
        drawMicro(g, Component.translatable("gui.dinoworld.slot.fossil").getString(), x + 48, y + 59, 0xFFE3C29B, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.find").getString(), x + 122, y + 59, accent, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.byprod").getString(), x + 144, y + 59, 0xFF9FB4C7, true);

        int st = menu.statusCode();
        int pct = max > 0 ? Math.min(100, 100 * prog / max) : 0;
        String status = st == 5
                ? Component.translatable("gui.dinoworld.status.failed").getString()
                : st == 3
                        ? Component.translatable("gui.dinoworld.status.output_full").getString()
                        : prog > 0
                                ? Component.translatable("gui.dinoworld.status.decoding", pct).getString()
                                : Component.translatable("gui.dinoworld.status.ready_arch").getString();
        drawMicro(g, status, x + 92, y + 25, (st == 3 || st == 5) ? 0xFFFF6E6E : 0xFFEAD4B5, true);
    }

    private void renderIncubator(GuiGraphics g, int x, int y, int accent) {
        int temp = menu.temperature();
        int prog = menu.progress();
        int max = menu.maxProgress();
        int pct = max > 0 ? Math.min(100, 100 * prog / max) : 0;

        // Vertical thermometer (x+14..x+24, y+22..y+66) for 0..45°C
        int tx = x + 14;
        int ty = y + 22;
        int th = 42;
        g.fill(tx, ty, tx + 10, ty + th, 0xFF0C1116);
        g.fill(tx + 1, ty + 1, tx + 9, ty + th - 1, 0xFF18222C);
        int fillH = Math.clamp(th * Math.clamp(temp, 0, 45) / 45, 2, th - 2);
        int mercury = temp >= 30 ? 0xFFFF7D2B : 0xFF47C2FF;
        g.fill(tx + 2, ty + th - 1 - fillH, tx + 8, ty + th - 1, mercury);
        // 30°C optimal threshold marker line (15/45 from top -> y + 14)
        int optY = ty + th - (th * 30 / 45);
        g.fill(tx - 2, optY, tx + 12, optY + 1, 0xFF7CFC7C);

        drawMicro(g, temp + "°C", x + 36, y + 44, temp >= 30 ? 0xFFFFB266 : 0xFF7CE0FF, true);

        // Wide horizontal incubation bar at top right of slots
        drawProgressBar(g, x + 50, y + 23, 114, 9, prog, max, accent);
        drawMicro(g, pct + "%", x + 107, y + 25, 0xFFFFFFFF, true);

        drawMicro(g, Component.translatable("gui.dinoworld.slot.egg").getString(), x + 64, y + 59, 0xFFD9C0A3, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.heater").getString(), x + 114, y + 59, 0xFFFFA861, true);

        int st = menu.statusCode();
        String msgKey = switch (st) {
            case 5 -> "gui.dinoworld.status.failed";
            case 3 -> "gui.dinoworld.status.clear_above";
            case 2 -> "gui.dinoworld.status.cold_slow";
            case 1 -> "gui.dinoworld.status.incubating";
            default -> "gui.dinoworld.status.idle_incubator";
        };
        int col = (st == 3 || st == 5) ? 0xFFFF6E6E : st == 2 ? 0xFF7CE0FF : 0xFFDDE8B8;
        drawMicro(g, Component.translatable(msgKey).getString(), x + 148, y + 40, col, true);
    }

    private void renderHybridChamber(GuiGraphics g, int x, int y, int accent) {
        // Pipes from slot 0 (24,24) and slot 1 (24,52) into amethyst slot 2 (62,38) -> output slot 3 (134,38)
        g.fill(x + 42, y + 31, x + 52, y + 33, 0xFF5D3F85);
        g.fill(x + 42, y + 59, x + 52, y + 61, 0xFF5D3F85);
        g.fill(x + 50, y + 31, x + 52, y + 61, 0xFF5D3F85);
        g.fill(x + 52, y + 45, x + 60, y + 47, 0xFF5D3F85);

        int prog = menu.progress();
        int max = menu.maxProgress();
        int stored = menu.mutagenStored();
        int cost = menu.mutagenCost();
        drawProgressBar(g, x + 84, y + 41, 44, 10, prog, max, accent);
        // Purple Mutagen DNA tank gauge (0..256) below progress bar
        int tankX = x + 84;
        int tankY = y + 56;
        g.fill(tankX, tankY, tankX + 44, tankY + 6, 0xFF120B1F);
        if (stored > 0) {
            int filled = Math.clamp(42 * Math.min(stored, 256) / 256, 2, 42);
            g.fill(tankX + 1, tankY + 1, tankX + 1 + filled, tankY + 5, 0xFFB84DFF);
        }
        String needTxt = stored + "/" + (cost > 0 ? Integer.toString(cost) : "30-100");
        drawMicro(g, needTxt, x + 106, y + 64, cost > 0 && stored < cost ? 0xFFFFCA66 : 0xFFE5B3FF, true);
        drawMicro(g, "DNA", x + 32, y + 43, 0xFFB89CE0, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.catalyst").getString(), x + 68, y + 59, 0xFFD89EFF, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.embryo").getString(), x + 142, y + 59, accent, true);

        int st = menu.statusCode();
        int pct = max > 0 ? Math.min(100, 100 * prog / max) : 0;
        String text = switch (st) {
            case 5 -> Component.translatable("gui.dinoworld.status.failed").getString();
            case 1 -> Component.translatable("gui.dinoworld.status.splicing", pct).getString();
            case 2 -> Component.translatable("gui.dinoworld.status.bad_pair").getString();
            case 3 -> Component.translatable("gui.dinoworld.status.need_amethyst", Math.max(30, cost)).getString();
            case 4 -> Component.translatable("gui.dinoworld.status.output_full").getString();
            default -> Component.translatable("gui.dinoworld.status.ready_hybrid").getString();
        };
        int color = (st == 2 || st == 4 || st == 5) ? 0xFFFF6E6E : st == 3 ? 0xFFFFCA66 : st == 1 ? 0xFFE5B3FF : 0xFFAD99CC;
        drawMicro(g, text, x + 114, y + 25, color, true);
    }

    private void renderFoodSynthesizer(GuiGraphics g, int x, int y, int accent) {
        g.fill(x + 54, y + 33, x + 62, y + 35, 0xFF2E613D);
        g.fill(x + 54, y + 59, x + 62, y + 61, 0xFF2E613D);
        g.fill(x + 60, y + 33, x + 62, y + 61, 0xFF2E613D);

        int prog = menu.progress();
        int max = menu.maxProgress();
        drawProgressBar(g, x + 64, y + 42, 50, 10, prog, max, accent);
        g.fill(x + 114, y + 46, x + 122, y + 48, prog > 0 ? accent : 0xFF2E613D);

        drawMicro(g, Component.translatable("gui.dinoworld.slot.food_in").getString(), x + 20, y + 43, 0xFF9ED4AB, true);
        drawMicro(g, Component.translatable("gui.dinoworld.slot.ration").getString(), x + 132, y + 59, accent, true);
        drawMicro(g, "2× → +45", x + 89, y + 31, 0xFF7BE897, true);

        int st = menu.statusCode();
        int pct = max > 0 ? Math.min(100, 100 * prog / max) : 0;
        String status = st == 5
                ? Component.translatable("gui.dinoworld.status.failed").getString()
                : st == 3
                        ? Component.translatable("gui.dinoworld.status.output_full").getString()
                        : prog > 0
                                ? Component.translatable("gui.dinoworld.status.compressing", pct).getString()
                                : Component.translatable("gui.dinoworld.status.ready_food").getString();
        drawMicro(g, status, x + 116, y + 22, (st == 3 || st == 5) ? 0xFFFF6E6E : 0xFFB8EBC4, true);
    }

    private void renderFeeder(GuiGraphics g, int x, int y) {
        int meat = 0, plant = 0, fish = 0, insect = 0;
        for (int i = 0; i < Math.min(LabStorage.SLOT_COUNT, menu.machineSlots()); i++) {
            ItemStack st = menu.slots.get(i).getItem();
            if (st.isEmpty()) continue;
            switch (FoodRules.kind(st)) {
                case "carnivore" -> meat += st.getCount();
                case "herbivore" -> plant += st.getCount();
                case "fish" -> fish += st.getCount();
                case "insect" -> insect += st.getCount();
                default -> {
                }
            }
        }
        drawMicro(g, Component.translatable("gui.dinoworld.feeder_radius").getString(), x + 42, y + 63, 0xFFD9BE98, true);

        int px = x + 78;
        drawDietGauge(g, px, y + 23, "gui.dinoworld.diet.carnivore", meat, 0xFFE05A47);
        drawDietGauge(g, px, y + 35, "gui.dinoworld.diet.herbivore", plant, 0xFF63C95B);
        drawDietGauge(g, px, y + 47, "gui.dinoworld.diet.fish", fish, 0xFF47B8E0);
        drawDietGauge(g, px, y + 59, "gui.dinoworld.diet.insect", insect, 0xFFC79B42);
    }

    private void drawDietGauge(GuiGraphics g, int x, int y, String langKey, int count, int barColor) {
        String lbl = font.plainSubstrByWidth(Component.translatable(langKey).getString(), 52);
        drawMicro(g, lbl, x, y + 1, 0xFFD8C6AE, false);
        int barX = x + 38;
        int barW = 34;
        g.fill(barX, y + 1, barX + barW, y + 7, 0xFF0C1116);
        if (count > 0) {
            int filled = Math.clamp(barW * Math.min(count, 64) / 64, 2, barW);
            g.fill(barX, y + 1, barX + filled, y + 7, barColor);
        }
        drawMicro(g, Integer.toString(count), barX + barW + 4, y + 1, count > 0 ? 0xFFFFFFFF : 0xFF6E7F91, false);
    }

    private void renderTimeMachine(GuiGraphics g, int x, int y, int accent) {
        int st = menu.statusCode();
        drawMicro(g, Component.translatable("gui.dinoworld.slot.core").getString(), x + 34, y + 57, accent, true);

        // Era readout box above Ignite button
        int bx = x + 54;
        int by = y + 22;
        g.fill(bx, by, bx + 112, by + 21, 0xFF101622);
        g.fill(bx + 1, by + 1, bx + 111, by + 20, 0xFF182236);

        String key = switch (st) {
            case 1 -> "gui.dinoworld.era.mesozoic";
            case 2 -> "gui.dinoworld.era.ice_age";
            case 3 -> "gui.dinoworld.era.blocked";
            case 4 -> "gui.dinoworld.era.active";
            default -> "gui.dinoworld.era.none";
        };
        int col = switch (st) {
            case 1 -> 0xFFFFB24D;
            case 2 -> 0xFF70EEFF;
            case 3 -> 0xFFFF6E6E;
            case 4 -> 0xFF7BFF9C;
            default -> 0xFF9EB0C4;
        };
        FormattedCharSequence line = font.split(Component.translatable(key), 132).getFirst();
        var pose = g.pose();
        pose.pushPose();
        pose.scale(0.8f, 0.8f, 1.0f);
        g.drawCenteredString(font, line, Math.round((bx + 56) / 0.8f), Math.round((by + 7) / 0.8f), col);
        pose.popPose();
    }
}
