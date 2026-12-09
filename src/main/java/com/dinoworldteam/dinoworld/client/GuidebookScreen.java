package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.GuidebookData;
import com.dinoworldteam.dinoworld.gameplay.GuidebookData.Entry;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.RecipeType;

public final class GuidebookScreen extends Screen {
    private record Formula(String label, List<ItemStack> inputs, ItemStack output) {}
    private record RowHit(int x, int y, int w, int h, Entry entry) {}

    private String activeCat = GuidebookData.CATEGORIES.getFirst();
    private String query = "";
    private String selectedId = "";
    private int listPage;
    private int bodyScroll;
    private int maxBodyScroll;

    private int bookW, bookH, left, top, leftW, rightX, rightW, rowsPerPage;
    private int bodyTop, bodyBottom;

    private EditBox searchBox;
    private Button prevBtn, nextBtn;
    private final List<Button> tabButtons = new ArrayList<>();
    private final List<Entry> filtered = new ArrayList<>();
    private final List<RowHit> rowHits = new ArrayList<>();
    private ItemStack hoveredTip = ItemStack.EMPTY;

    private static final long FLIP_DURATION_MS = 280L;
    private long flipStartMs;
    private int flipDir = 1;

    private void triggerFlip(int dir) {
        flipDir = dir >= 0 ? 1 : -1;
        flipStartMs = Util.getMillis();
        Minecraft mc = Minecraft.getInstance();
        if (mc != null) {
            mc.getSoundManager().play(SimpleSoundInstance.forUI(
                    SoundEvents.BOOK_PAGE_TURN, 0.95f + (float) Math.random() * 0.1f, 0.7f));
        }
    }

    public GuidebookScreen() {
        super(Component.translatable("guide.dinoworld.title"));
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    private boolean isVi() {
        return Component.translatable("guide.dinoworld.lang").getString().equals("vi");
    }

    private static ItemStack resolveStack(String spec) {
        if (spec == null || spec.isBlank()) return ItemStack.EMPTY;
        int count = 1;
        String id = spec;
        int star = spec.indexOf('*');
        if (star > 0) {
            id = spec.substring(0, star);
            try {
                count = Math.max(1, Integer.parseInt(spec.substring(star + 1)));
            } catch (NumberFormatException ignored) {
            }
        }
        var loc = id.contains(":") ? ResourceLocation.parse(id) : DinoWorld.id(id);
        Item item = BuiltInRegistries.ITEM.get(loc);
        return item == Items.AIR ? ItemStack.EMPTY : new ItemStack(item, count);
    }

    @Override
    protected void init() {
        bookW = Math.min(372, Math.max(280, width - 16));
        bookH = Math.min(234, Math.max(188, height - 30));
        left = (width - bookW) / 2;
        top = (height - bookH) / 2 + 8;
        leftW = 142;
        rightX = left + leftW + 14;
        rightW = bookW - leftW - 22;
        rowsPerPage = Math.max(5, (bookH - 58) / 18);

        tabButtons.clear();
        int cats = GuidebookData.CATEGORIES.size();
        int tabsAvail = bookW - 28;
        int gap = 2;
        int tabW = (tabsAvail - gap * (cats - 1)) / cats;
        for (int i = 0; i < cats; i++) {
            String cat = GuidebookData.CATEGORIES.get(i);
            int tx = left + 4 + i * (tabW + gap);
            Button btn = Button.builder(Component.translatable("guide.dinoworld.cat." + cat), b -> {
                int oldIdx = GuidebookData.CATEGORIES.indexOf(activeCat);
                int newIdx = GuidebookData.CATEGORIES.indexOf(cat);
                activeCat = cat;
                if (!query.isBlank() && searchBox != null) {
                    query = "";
                    searchBox.setValue("");
                }
                rebuildFilter(true);
                if (oldIdx != newIdx) triggerFlip(newIdx >= oldIdx ? 1 : -1);
            }).bounds(tx, top - 19, tabW, 18).build();
            tabButtons.add(btn);
            addRenderableWidget(btn);
        }

        addRenderableWidget(Button.builder(Component.literal("×"), b -> onClose())
                .bounds(left + bookW - 20, top - 19, 18, 18).build());

        searchBox = new EditBox(font, left + 8, top + 8, leftW - 14, 15, Component.translatable("guide.dinoworld.search"));
        searchBox.setMaxLength(48);
        searchBox.setValue(query);
        searchBox.setHint(Component.translatable("guide.dinoworld.search"));
        searchBox.setResponder(q -> {
            query = q;
            rebuildFilter(true);
        });
        addRenderableWidget(searchBox);

        int footY = top + bookH - 22;
        prevBtn = Button.builder(Component.literal("<"), b -> {
            if (listPage > 0) {
                listPage--;
                triggerFlip(-1);
            }
        }).bounds(left + 8, footY, 20, 14).build();
        nextBtn = Button.builder(Component.literal(">"), b -> {
            int maxPage = Math.max(0, (filtered.size() - 1) / rowsPerPage);
            if (listPage < maxPage) {
                listPage++;
                triggerFlip(1);
            }
        }).bounds(left + leftW - 26, footY, 20, 14).build();
        addRenderableWidget(prevBtn);
        addRenderableWidget(nextBtn);

        rebuildFilter(false);
    }

    private void rebuildFilter(boolean resetScroll) {
        filtered.clear();
        String q = query.trim().toLowerCase(Locale.ROOT);
        for (Entry e : GuidebookData.entries()) {
            if (q.isEmpty()) {
                if (e.category().equals(activeCat)) filtered.add(e);
            } else {
                if (matchesQuery(e, q)) filtered.add(e);
            }
        }
        if (resetScroll) {
            listPage = 0;
            bodyScroll = 0;
        }
        if (!filtered.isEmpty() && filtered.stream().noneMatch(e -> e.id().equals(selectedId))) {
            selectedId = filtered.getFirst().id();
            bodyScroll = 0;
        }
        int maxPage = Math.max(0, (filtered.size() - 1) / rowsPerPage);
        listPage = Math.clamp(listPage, 0, maxPage);
        if (prevBtn != null && nextBtn != null) {
            prevBtn.active = listPage > 0;
            nextBtn.active = listPage < maxPage;
        }
    }

    private static boolean matchesQuery(Entry e, String q) {
        if (e.enTitle().toLowerCase(Locale.ROOT).contains(q)) return true;
        if (e.viTitle().toLowerCase(Locale.ROOT).contains(q)) return true;
        if (e.enBody().toLowerCase(Locale.ROOT).contains(q)) return true;
        if (e.viBody().toLowerCase(Locale.ROOT).contains(q)) return true;
        for (String id : e.items()) {
            if (id.toLowerCase(Locale.ROOT).contains(q)) return true;
            var st = resolveStack(id);
            if (!st.isEmpty() && st.getHoverName().getString().toLowerCase(Locale.ROOT).contains(q)) return true;
        }
        return false;
    }

    private Entry currentEntry() {
        for (Entry e : filtered) {
            if (e.id().equals(selectedId)) return e;
        }
        return filtered.isEmpty() ? null : filtered.getFirst();
    }

    private Formula resolveFormula(Entry e, boolean vi) {
        if (e == null) return null;
        if (e.formulaOutput() != null && !e.formulaOutput().isBlank() && e.formulaInputs() != null && !e.formulaInputs().isEmpty()) {
            List<ItemStack> ins = new ArrayList<>();
            for (String s : e.formulaInputs()) {
                ItemStack st = resolveStack(s);
                if (!st.isEmpty()) ins.add(st);
            }
            ItemStack out = resolveStack(e.formulaOutput());
            if (!ins.isEmpty() && !out.isEmpty()) {
                String lbl = vi ? e.formulaLabelVi() : e.formulaLabelEn();
                if (lbl == null || lbl.isBlank()) lbl = Component.translatable("guide.dinoworld.recipe").getString();
                return new Formula(lbl, ins, out);
            }
        }
        if (e.items().isEmpty()) return null;
        var mc = Minecraft.getInstance();
        if (mc.level == null) return null;
        Item target = resolveStack(e.items().getFirst()).getItem();
        if (target == Items.AIR) return null;
        var regs = mc.level.registryAccess();
        for (var holder : mc.level.getRecipeManager().getAllRecipesFor(RecipeType.CRAFTING)) {
            ItemStack res = holder.value().getResultItem(regs);
            if (!res.isEmpty() && res.getItem() == target) {
                Map<Item, Integer> grouped = new LinkedHashMap<>();
                for (var ing : holder.value().getIngredients()) {
                    ItemStack[] choices = ing.getItems();
                    if (choices.length == 0) continue;
                    grouped.merge(choices[0].getItem(), 1, Integer::sum);
                }
                if (!grouped.isEmpty()) {
                    List<ItemStack> ins = new ArrayList<>();
                    grouped.forEach((item, cnt) -> ins.add(new ItemStack(item, cnt)));
                    return new Formula(Component.translatable("guide.dinoworld.recipe").getString(), ins, res.copy());
                }
            }
        }
        return null;
    }

    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partial) {
        super.renderBackground(g, mouseX, mouseY, partial);
        // Leather cover & brass corners
        g.fill(left - 3, top - 3, left + bookW + 3, top + bookH + 3, 0xFF1A2821);
        g.fill(left - 2, top - 2, left + bookW + 2, top + bookH + 2, 0xFF284236);
        g.fill(left - 3, top - 3, left + 7, top + 7, 0xFFD4A646);
        g.fill(left + bookW - 7, top - 3, left + bookW + 3, top + 7, 0xFFD4A646);
        g.fill(left - 3, top + bookH - 7, left + 7, top + bookH + 3, 0xFFD4A646);
        g.fill(left + bookW - 7, top + bookH - 7, left + bookW + 3, top + bookH + 3, 0xFFD4A646);

        // Cream double parchment pages & spine shadow
        g.fill(left, top, left + bookW, top + bookH, 0xFFE8DAB8);
        g.fill(left + 3, top + 3, left + leftW + 3, top + bookH - 3, 0xFFF5ECD6);
        g.fill(left + leftW + 3, top + 3, left + leftW + 10, top + bookH - 3, 0xFFCDBB95);
        g.fill(left + leftW + 5, top + 3, left + leftW + 8, top + bookH - 3, 0xFFB8A278);
        g.fill(left + leftW + 10, top + 3, left + bookW - 3, top + bookH - 3, 0xFFF5ECD6);

        // Active tab gold underline accent
        int idx = GuidebookData.CATEGORIES.indexOf(activeCat);
        if (idx >= 0 && idx < tabButtons.size() && query.isBlank()) {
            Button activeBtn = tabButtons.get(idx);
            g.fill(activeBtn.getX(), activeBtn.getY() + activeBtn.getHeight() - 2,
                    activeBtn.getX() + activeBtn.getWidth(), activeBtn.getY() + activeBtn.getHeight() + 1, 0xFFE5B84B);
        }
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
        hoveredTip = ItemStack.EMPTY;
        rowHits.clear();
        super.render(g, mouseX, mouseY, partial);

        boolean vi = isVi();
        // Left page entry list
        int listTop = top + 27;
        int start = listPage * rowsPerPage;
        int maxPage = Math.max(0, (filtered.size() - 1) / rowsPerPage);
        if (prevBtn != null && nextBtn != null) {
            prevBtn.active = listPage > 0;
            nextBtn.active = listPage < maxPage;
        }
        String pageStr = filtered.isEmpty() ? "0/0" : (listPage + 1) + "/" + (maxPage + 1);
        g.drawCenteredString(font, pageStr, left + leftW / 2, top + bookH - 19, 0x5A4028);

        if (filtered.isEmpty()) {
            g.drawWordWrap(font, Component.translatable("guide.dinoworld.no_results"), left + 10, listTop + 12, leftW - 18, 0x7A5C3D);
        } else {
            for (int r = 0; r < rowsPerPage && start + r < filtered.size(); r++) {
                Entry e = filtered.get(start + r);
                int ry = listTop + r * 18;
                int rx = left + 6;
                int rw = leftW - 10;
                boolean sel = e.id().equals(selectedId);
                boolean hov = mouseX >= rx && mouseX < rx + rw && mouseY >= ry && mouseY < ry + 17;
                if (sel) {
                    g.fill(rx, ry, rx + rw, ry + 17, 0xFFE5C88B);
                    g.fill(rx, ry, rx + 2, ry + 17, 0xFF8C5319);
                } else if (hov) {
                    g.fill(rx, ry, rx + rw, ry + 17, 0xFFEBE0C4);
                }
                ItemStack icon = e.items().isEmpty() ? ItemStack.EMPTY : resolveStack(e.items().getFirst());
                if (!icon.isEmpty()) {
                    renderSlotItem(g, icon, rx + 2, ry + 1, mouseX, mouseY, false);
                }
                int textX = rx + (icon.isEmpty() ? 4 : 20);
                String title = vi ? e.viTitle() : e.enTitle();
                String trimmed = font.plainSubstrByWidth(title, rx + rw - textX - 2);
                g.drawString(font, trimmed, textX, ry + 5, sel ? 0x2B1A0C : 0x4A331E, false);
                rowHits.add(new RowHit(rx, ry, rw, 17, e));
            }
        }

        // Right page detail view
        Entry active = currentEntry();
        if (active != null) {
            renderRightPage(g, active, vi, mouseX, mouseY);
        }

        renderPageFlipAnimation(g);

        if (!hoveredTip.isEmpty()) {
            g.renderTooltip(font, hoveredTip, mouseX, mouseY);
        }
    }

    private void renderRightPage(GuiGraphics g, Entry active, boolean vi, int mouseX, int mouseY) {
        int slotCount = Math.min(4, active.items().size());
        int slotsW = slotCount > 0 ? slotCount * 19 + 4 : 0;
        for (int i = 0; i < slotCount; i++) {
            ItemStack st = resolveStack(active.items().get(i));
            int sx = rightX + i * 19;
            int sy = top + 9;
            drawSlotFrame(g, sx, sy);
            renderSlotItem(g, st, sx + 1, sy + 1, mouseX, mouseY, false);
        }

        String title = vi ? active.viTitle() : active.enTitle();
        int titleX = rightX + slotsW;
        int titleMaxW = Math.max(40, rightW - slotsW - 4);
        List<FormattedCharSequence> titleLines = font.split(Component.literal(title), titleMaxW);
        for (int i = 0; i < Math.min(2, titleLines.size()); i++) {
            g.drawString(font, titleLines.get(i), titleX, top + 9 + i * 10, 0x362110, false);
        }
        String catLabel = Component.translatable("guide.dinoworld.cat." + active.category()).getString();
        if (active.items().size() > 1) {
            catLabel = catLabel + " · " + active.items().size();
        }
        if (titleLines.size() <= 1) {
            g.drawString(font, catLabel, titleX, top + 20, 0x7A5A3A, false);
        }

        g.fill(rightX, top + 31, rightX + rightW - 2, top + 32, 0xFFCDB991);

        Formula formula = resolveFormula(active, vi);
        bodyTop = top + 36;
        bodyBottom = top + bookH - (formula != null ? 44 : 10);

        String body = vi ? active.viBody() : active.enBody();
        int textW = rightW - 10;
        List<FormattedCharSequence> lines = font.split(Component.literal(body), textW);
        int lineH = 10;
        int visibleH = Math.max(10, bodyBottom - bodyTop);
        int totalH = lines.size() * lineH;
        maxBodyScroll = Math.max(0, totalH - visibleH);
        bodyScroll = Math.clamp(bodyScroll, 0, maxBodyScroll);

        g.enableScissor(rightX, bodyTop, rightX + rightW, bodyBottom);
        for (int i = 0; i < lines.size(); i++) {
            int ly = bodyTop + i * lineH - bodyScroll;
            if (ly + lineH < bodyTop || ly > bodyBottom) continue;
            g.drawString(font, lines.get(i), rightX, ly, 0x3D2917, false);
        }
        g.disableScissor();

        if (maxBodyScroll > 0) {
            int trackX = rightX + rightW - 4;
            g.fill(trackX, bodyTop, trackX + 2, bodyBottom, 0xFFD9C7A1);
            int thumbH = Math.max(12, visibleH * visibleH / totalH);
            int thumbY = bodyTop + (visibleH - thumbH) * bodyScroll / maxBodyScroll;
            g.fill(trackX, thumbY, trackX + 2, thumbY + thumbH, 0xFF8C6239);
        }

        if (formula != null) {
            int fy = bodyBottom + 5;
            g.fill(rightX, fy - 2, rightX + rightW - 2, fy - 1, 0xFFCDB991);
            g.drawString(font, font.plainSubstrByWidth(formula.label(), rightW - 4), rightX, fy + 1, 0x6B4A2B, false);
            int sy = fy + 11;
            int sx = rightX;
            int shown = Math.min(6, formula.inputs().size());
            int step = shown > 5 ? 19 : 20;
            for (int i = 0; i < shown; i++) {
                drawSlotFrame(g, sx, sy);
                renderSlotItem(g, formula.inputs().get(i), sx + 1, sy + 1, mouseX, mouseY, true);
                sx += step;
            }
            g.drawString(font, "→", sx + 1, sy + 5, 0x5C3D22, false);
            sx += 13;
            drawSlotFrame(g, sx, sy);
            renderSlotItem(g, formula.output(), sx + 1, sy + 1, mouseX, mouseY, true);
        }
    }

    private static void drawSlotFrame(GuiGraphics g, int x, int y) {
        g.fill(x, y, x + 18, y + 18, 0xFFA68E68);
        g.fill(x + 1, y + 1, x + 17, y + 17, 0xFFD8C6A0);
    }

    private void renderSlotItem(GuiGraphics g, ItemStack stack, int x, int y, int mouseX, int mouseY, boolean decorate) {
        if (stack.isEmpty()) return;
        g.renderItem(stack, x, y);
        if (decorate && stack.getCount() > 1) {
            g.renderItemDecorations(font, stack, x, y);
        }
        if (mouseX >= x && mouseX < x + 16 && mouseY >= y && mouseY < y + 16) {
            hoveredTip = stack;
        }
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0) {
            for (RowHit hit : rowHits) {
                if (mouseX >= hit.x() && mouseX < hit.x() + hit.w() && mouseY >= hit.y() && mouseY < hit.y() + hit.h()) {
                    if (!hit.entry().id().equals(selectedId)) {
                        selectedId = hit.entry().id();
                        bodyScroll = 0;
                        triggerFlip(1);
                    }
                    return true;
                }
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void renderPageFlipAnimation(GuiGraphics g) {
        if (flipStartMs <= 0L) return;
        long elapsed = Util.getMillis() - flipStartMs;
        if (elapsed >= FLIP_DURATION_MS) {
            flipStartMs = 0L;
            return;
        }
        float t = Mth.clamp((float) elapsed / FLIP_DURATION_MS, 0.0f, 1.0f);
        // Cubic ease-in-out
        float eased = t < 0.5f ? 4.0f * t * t * t : 1.0f - (float) Math.pow(-2.0f * t + 2.0f, 3) * 0.5f;
        float cos = (float) Math.cos(eased * Math.PI); // +1 -> 0 -> -1
        float foldRatio = Math.abs(cos);

        int pageTop = top + 4;
        int pageBot = top + bookH - 4;
        int spineX = left + leftW + 6;
        int leftSpan = leftW + 3;
        int rightSpan = bookW - leftW - 10;

        boolean movingRightToLeft = flipDir >= 0;
        boolean sheetOnRight = (cos >= 0.0f) == movingRightToLeft;
        int span = sheetOnRight ? rightSpan : leftSpan;
        int sheetW = Math.max(2, Math.round(span * foldRatio));

        int sx0 = sheetOnRight ? spineX : spineX - sheetW;
        int sx1 = sheetOnRight ? spineX + sheetW : spineX;

        // Subtle shadow across underlying page
        int shadowAlpha = Mth.clamp(Math.round((1.0f - foldRatio) * 105.0f), 12, 105);
        int shadowW = Math.max(6, Math.round(span * 0.25f * (1.0f - foldRatio * 0.5f)));
        if (sheetOnRight) {
            g.fill(sx1, pageTop, Math.min(left + bookW - 3, sx1 + shadowW), pageBot, (shadowAlpha << 24));
        } else {
            g.fill(Math.max(left + 3, sx0 - shadowW), pageTop, sx0, pageBot, (shadowAlpha << 24));
        }

        // Turning parchment sheet with shaded curl highlight along leading edge
        int edgeLift = Math.round((1.0f - foldRatio) * 5.0f);
        int yTop = pageTop - edgeLift / 2;
        int yBot = pageBot + edgeLift / 2;
        int sheetCol = 0xFAF3E0;
        int shadeCol = 0xE2D0AA;
        int sheetAlpha = 235;
        if (sheetOnRight) {
            g.fillGradient(sx0, yTop, sx1, yBot, (sheetAlpha << 24) | sheetCol, (sheetAlpha << 24) | shadeCol);
            g.fill(sx1 - 2, yTop, sx1, yBot, 0xFFDFB85A);
            g.fill(sx0, yTop, sx0 + 2, yBot, 0x888E7347);
        } else {
            g.fillGradient(sx0, yTop, sx1, yBot, (sheetAlpha << 24) | sheetCol, (sheetAlpha << 24) | shadeCol);
            g.fill(sx0, yTop, sx0 + 2, yBot, 0xFFDFB85A);
            g.fill(sx1 - 2, yTop, sx1, yBot, 0x888E7347);
        }
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (mouseX >= rightX - 4) {
            bodyScroll = Math.clamp(bodyScroll - (int) (scrollY * 14), 0, maxBodyScroll);
            return true;
        }
        if (mouseX >= left && mouseX < rightX - 4) {
            int maxPage = Math.max(0, (filtered.size() - 1) / rowsPerPage);
            if (scrollY < 0 && listPage < maxPage) {
                listPage++;
                triggerFlip(1);
            } else if (scrollY > 0 && listPage > 0) {
                listPage--;
                triggerFlip(-1);
            }
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (searchBox != null && searchBox.isFocused()) {
            if (keyCode == 256) {
                onClose();
                return true;
            }
            if (searchBox.keyPressed(keyCode, scanCode, modifiers)) return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
