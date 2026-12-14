package com.dinoworldteam.dinoworld.gameplay;
import java.util.*;
import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.*;
import net.minecraft.core.particles.*;
import net.minecraft.core.registries.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.util.RandomSource;
import net.minecraft.world.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.templatesystem.BlockIgnoreProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.*;
import org.joml.Vector3f;

public final class TimeTravel{
    public static final int BOSS_GRID_SPACING=1280;
    public static final int BOSS_MAX_JITTER=120;
    private static final VoxelShape MACHINE_SHAPE=Shapes.or(Block.box(0,0,0,16,10.5,16),Block.box(4,10.5,4,12,16,12));
    private static final DeferredRegister<EntityType<?>> TYPES=DeferredRegister.create(Registries.ENTITY_TYPE,DinoWorld.ID);
    public static final DeferredHolder<EntityType<?>,EntityType<EraBoss>> TYRANT=type(false),ALPHA=type(true);
    private static DeferredHolder<EntityType<?>,EntityType<EraBoss>> type(boolean frost){
        String id=frost?"boss_alpha_mammoth":"boss_tyrant_trex";
        return TYPES.register(id,()->EntityType.Builder.<EraBoss>of((t,l)->new EraBoss(t,l,frost),MobCategory.MONSTER).sized(4.8f,6.2f).clientTrackingRange(14).build(DinoWorld.id(id).toString()));
    }
    public static boolean isEra(Level level){
        return level.dimension().location().equals(DinoWorld.id("dinosaur_era"))||level.dimension().location().equals(DinoWorld.id("ice_age_era"));
    }
    public static void register(IEventBus bus){
        TYPES.register(bus);
        NeoForge.EVENT_BUS.addListener(TimeTravel::finishContacts);
        bus.addListener((EntityAttributeCreationEvent e)->{e.put(TYRANT.get(),EraBoss.attributes(false));e.put(ALPHA.get(),EraBoss.attributes(true));});
        NeoForge.EVENT_BUS.addListener((PlayerTickEvent.Post e)->{
            if(e.getEntity() instanceof ServerPlayer sp && sp.tickCount%40==0 && sp.level() instanceof ServerLevel sl && isEra(sl)){
                boolean ice=sl.dimension().location().getPath().equals("ice_age_era");
                int[] sec=nearestBossSector(sp.blockPosition());
                BlockPos center=bossCenterForSector(sec[0],sec[1]);
                double distSq=sp.distanceToSqr(center.getX()+0.5,sp.getY(),center.getZ()+0.5);
                if(distSq<=88.0*88.0) ensureBossSectorAt(sl,sec[0],sec[1],ice);
            }
        });
    }
    // A collision callback is still iterating the source coordinates. Changing levels
    // inside it makes the rest of that loop synchronously load unrelated terrain.
    private record Contact(ResourceKey<Level> source, BlockPos pos, PortalGateBlock gate) {}
    private static final Map<ServerPlayer,Contact> CONTACTS=new WeakHashMap<>();

    // All machines share one Ice Age arrival. Keep no player, world or server
    // references in the request, and never schedule a player transfer here.
    private record IceActivation(ResourceKey<Level> source, BlockPos gate, int expires) {}
    private static final Map<MinecraftServer,IceActivation> ICE_WARMUP=new WeakHashMap<>();

    static void prepareIceKey(ServerLevel source) {
        if(isEra(source)) return;
        var target=source.getServer().getLevel(eraKey(true));
        if(target!=null) prepareEntry(target,true);
    }

    private static void finishIceActivation(MinecraftServer server) {
        var activation=ICE_WARMUP.get(server);
        if(activation==null)return;
        var source=server.getLevel(activation.source());
        var target=server.getLevel(eraKey(true));
        var gate=activation.gate();
        if(server.getTickCount()>=activation.expires() || source==null || target==null
                || !source.isLoaded(gate)
                || !(source.getBlockState(gate).getBlock() instanceof PortalGateBlock block && block.ice)
                || !source.hasNearbyAlivePlayer(gate.getX()+.5,gate.getY(),gate.getZ()+.5,16)) {
            ICE_WARMUP.remove(server);
            return;
        }
        var arena=arenaData(target);
        if(!arena.entryBuilt) {
            var pos=arena.entryPos==null ? arena.pendingEntry : arena.entryPos;
            if(pos==null || !DestinationChunks.loadedAround(target,pos,16))return;
            ensureLanding(target,arena,true);
        }
        ICE_WARMUP.remove(server);
    }

    private static void finishContacts(net.neoforged.neoforge.event.tick.ServerTickEvent.Post event){
        finishIceActivation(event.getServer());
        if(CONTACTS.isEmpty())return;
        var batch=new HashMap<>(CONTACTS);
        CONTACTS.clear();
        batch.forEach((player,contact)->{
            if(player.server!=event.getServer() || !player.isAlive() || player.isRemoved()
                    || player.isOnPortalCooldown() || !player.level().dimension().equals(contact.source()))return;
            var pos=contact.pos();
            if(player.getBoundingBox().intersects(new net.minecraft.world.phys.AABB(pos))
                    && player.level().isLoaded(pos) && player.level().getBlockState(pos).is(contact.gate())){
                travel(player,contact.gate().ice);
            }
        });
    }

    static Block block(String name,BlockBehaviour.Properties p){
        if(name.equals("frost_spike"))return new Block(BlockBehaviour.Properties.ofFullCopy(Blocks.ICE)){
            @Override protected void tick(BlockState s,ServerLevel w,BlockPos pos,RandomSource r){w.removeBlock(pos,false);}
        };
        if(name.endsWith("_gate"))return new PortalGateBlock(name.startsWith("ice_age"));
        return new TimeMachineBlock(p);
    }
    private static Direction normalizeHorizontal(Direction facing){
        return facing!=null && facing.getAxis().isHorizontal()?facing:Direction.NORTH;
    }
    static boolean canPlaceSidePortal(Level world,BlockPos tmPos,Direction facing){
        Direction dir=normalizeHorizontal(facing);
        Direction right=dir.getCounterClockWise();
        for(int col=1;col<=4;col++){
            for(int dy=0;dy<=4;dy++){
                BlockPos p=tmPos.relative(right,col).above(dy);
                if(world.isOutsideBuildHeight(p) || world.getBlockState(p).getDestroySpeed(world,p)<0)return false;
            }
        }
        return true;
    }
    static boolean hasSidePortal(Level world,BlockPos tmPos,Direction facing){
        Direction dir=normalizeHorizontal(facing);
        Direction right=dir.getCounterClockWise();
        return world.getBlockState(tmPos.relative(right,2).above()).getBlock() instanceof PortalGateBlock;
    }
    static void placePortalSide(Level world,BlockPos tmPos,boolean ice,Direction facing){
        Direction dir=normalizeHorizontal(facing);
        placePortal(world,tmPos.relative(dir.getCounterClockWise(),1),ice,dir);
        // Activation authorizes the shrine. Travel still requires a live contact.
        if(world instanceof ServerLevel source && !isEra(source)){
            var target=source.getServer().getLevel(eraKey(ice));
            if(target!=null){
                prepareEntry(target,ice);
                if(ice && !arenaData(target).entryBuilt){
                    var gate=tmPos.relative(dir.getCounterClockWise(),2).above().immutable();
                    ICE_WARMUP.put(source.getServer(),new IceActivation(source.dimension(),gate,
                            source.getServer().getTickCount()+80));
                }
            }
        }
    }
    /** Builds a full 4x5 portal frame (2x3 interior gate) starting at originBottomLeft extending along facing.getCounterClockWise(). */
    static void placePortal(Level world,BlockPos originBottomLeft,boolean ice,Direction facing){
        Direction dir=normalizeHorizontal(facing);
        Direction right=dir.getCounterClockWise();
        Block gate=BuiltInRegistries.BLOCK.get(DinoWorld.id(ice?"ice_age_gate":"mesozoic_gate"));
        Block primary=ice?Blocks.QUARTZ_BLOCK:Blocks.OBSIDIAN;
        Block accent=ice?Blocks.BLUE_ICE:Blocks.GILDED_BLACKSTONE;
        for(int col=0;col<4;col++){
            for(int dy=0;dy<5;dy++){
                BlockPos p=originBottomLeft.relative(right,col).above(dy);
                boolean border=col==0||col==3||dy==0||dy==4;
                if(border){
                    Block b=((dy==0||dy==4)&&(col==1||col==2))?accent:primary;
                    world.setBlockAndUpdate(p,b.defaultBlockState());
                }else{
                    BlockState st=gate.defaultBlockState()
                            .setValue(BlockStateProperties.HORIZONTAL_FACING,dir)
                            .setValue(BlockStateProperties.DOUBLE_BLOCK_HALF,dy==1?DoubleBlockHalf.LOWER:DoubleBlockHalf.UPPER);
                    world.setBlock(p,st,Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
        for(int col=1;col<=2;col++){
            for(int dy=1;dy<=3;dy++){
                world.blockUpdated(originBottomLeft.relative(right,col).above(dy),gate);
            }
        }
    }
    private static final class PortalGateBlock extends Block {
        private static final EnumProperty<Direction> FACING=BlockStateProperties.HORIZONTAL_FACING;
        private static final EnumProperty<DoubleBlockHalf> HALF=BlockStateProperties.DOUBLE_BLOCK_HALF;
        private static final VoxelShape SHAPE_NS=Block.box(0,0,5,16,16,11);
        private static final VoxelShape SHAPE_EW=Block.box(5,0,0,11,16,16);
        private static final DustParticleOptions AMBER_DUST=new DustParticleOptions(new Vector3f(1.0f,0.68f,0.14f),0.95f);
        private static final DustParticleOptions CRYO_DUST=new DustParticleOptions(new Vector3f(0.18f,0.86f,0.98f),0.95f);
        private final boolean ice;
        PortalGateBlock(boolean ice){
            super(BlockBehaviour.Properties.ofFullCopy(Blocks.NETHER_PORTAL).noCollission().noOcclusion().lightLevel(s->14).strength(-1,3600000));
            this.ice=ice;
            registerDefaultState(defaultBlockState().setValue(FACING,Direction.NORTH).setValue(HALF,DoubleBlockHalf.LOWER));
        }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> builder){builder.add(FACING,HALF);}
        @Override protected BlockState rotate(BlockState state,Rotation rot){return state.setValue(FACING,rot.rotate(state.getValue(FACING)));}
        @Override protected BlockState mirror(BlockState state,Mirror mirror){return rotate(state, mirror.getRotation(state.getValue(FACING)));}
        @Override protected VoxelShape getShape(BlockState state,BlockGetter level,BlockPos pos,CollisionContext ctx){
            return state.getValue(FACING).getAxis()==Direction.Axis.Z?SHAPE_NS:SHAPE_EW;
        }
        @Override protected BlockState updateShape(BlockState state,Direction side,BlockState other,LevelAccessor world,BlockPos pos,BlockPos neighbor){
            if(side.getAxis()==Direction.Axis.Y && other.isAir())return Blocks.AIR.defaultBlockState();
            Direction along=state.getValue(FACING).getClockWise();
            if(side.getAxis()==along.getAxis() && other.isAir())return Blocks.AIR.defaultBlockState();
            return super.updateShape(state,side,other,world,pos,neighbor);
        }
        @Override protected void entityInside(BlockState s,Level l,BlockPos pos,Entity entity){
            if(entity instanceof ServerPlayer sp && sp.level()==l && !sp.isOnPortalCooldown())
                CONTACTS.put(sp,new Contact(l.dimension(),pos.immutable(),this));
        }
        @Override public void animateTick(BlockState state,Level level,BlockPos pos,RandomSource random){
            boolean ew=state.getValue(FACING).getAxis()==Direction.Axis.X;
            double cx=pos.getX()+0.5;
            double cy=pos.getY()+(state.getValue(HALF)==DoubleBlockHalf.UPPER?0.35:0.65);
            double cz=pos.getZ()+0.5;
            DustParticleOptions dust=ice?CRYO_DUST:AMBER_DUST;
            for(int i=0;i<2;i++){
                double spread=(random.nextDouble()-0.5)*0.9;
                double dy=(random.nextDouble()-0.5)*0.7;
                double off=(random.nextDouble()-0.5)*0.22;
                double x=ew?cx+off:cx+spread;
                double y=cy+dy;
                double z=ew?cz+spread:cz+off;
                double vx=ew?(random.nextDouble()-0.5)*0.03:-spread*0.04;
                double vy=ice?-0.02:0.025;
                double vz=ew?-spread*0.04:(random.nextDouble()-0.5)*0.03;
                level.addParticle(dust,x,y,z,vx,vy,vz);
            }
            if(random.nextInt(3)==0){
                double spread=(random.nextDouble()-0.5)*0.8;
                double off=(random.nextDouble()-0.5)*0.2;
                double x=ew?cx+off:cx+spread;
                double z=ew?cz+spread:cz+off;
                double y=pos.getY()+0.15+random.nextDouble()*0.75;
                if(ice)level.addParticle(ParticleTypes.SNOWFLAKE,x,y,z,0.0,-0.02,0.0);
                else level.addParticle(random.nextBoolean()?ParticleTypes.FLAME:ParticleTypes.SMALL_FLAME,x,y,z,0.0,0.02,0.0);
            }
        }
    }
    private static final class TimeMachineBlock extends Block implements net.minecraft.world.level.block.EntityBlock {
        TimeMachineBlock(BlockBehaviour.Properties p){
            super(p);
            registerDefaultState(defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH));
        }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> builder){builder.add(BlockStateProperties.HORIZONTAL_FACING);}
        @Override public BlockState getStateForPlacement(BlockPlaceContext ctx){return defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,ctx.getHorizontalDirection().getOpposite());}
        @Override protected BlockState rotate(BlockState state,Rotation rot){return state.setValue(BlockStateProperties.HORIZONTAL_FACING,rot.rotate(state.getValue(BlockStateProperties.HORIZONTAL_FACING)));}
        @Override protected BlockState mirror(BlockState state,Mirror mirror){return rotate(state, mirror.getRotation(state.getValue(BlockStateProperties.HORIZONTAL_FACING)));}
        @Override protected VoxelShape getShape(BlockState state,BlockGetter level,BlockPos pos,CollisionContext ctx){return MACHINE_SHAPE;}
        @Override public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(BlockPos pos,BlockState state){return new LabStorage(pos,state);}
        @Override protected void onRemove(BlockState old,Level level,BlockPos pos,BlockState next,boolean moved){
            if(old.getBlock()!=next.getBlock()){
                if(level.getBlockEntity(pos) instanceof LabStorage lab)Containers.dropContents(level,pos,lab);
                Direction right=normalizeHorizontal(old.getValue(BlockStateProperties.HORIZONTAL_FACING)).getCounterClockWise();
                for(int col=2;col<=3;col++)for(int dy=1;dy<=3;dy++){
                    BlockPos gp=pos.relative(right,col).above(dy);
                    if(level.getBlockState(gp).getBlock() instanceof PortalGateBlock)level.removeBlock(gp,false);
                }
            }
            super.onRemove(old,level,pos,next,moved);
        }
        @Override protected InteractionResult useWithoutItem(BlockState s,Level l,BlockPos pos,Player player,BlockHitResult hit){
            if(!l.isClientSide && l.getBlockEntity(pos) instanceof LabStorage lab && player instanceof ServerPlayer sp){
                lab.setOperator(sp);
                sp.openMenu(lab,buf->{buf.writeBlockPos(pos);buf.writeUtf(lab.machineId());});
            }
            return InteractionResult.sidedSuccess(l.isClientSide);
        }
        @Override protected ItemInteractionResult useItemOn(ItemStack stack,BlockState s,Level l,BlockPos pos,Player player,InteractionHand hand,BlockHitResult hit){
            boolean ice=stack.is(Expansion.item("ice_age_portal_key"));
            if(!ice&&!stack.is(Expansion.item("mesozoic_portal_key")))return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
            Direction facing=s.getValue(BlockStateProperties.HORIZONTAL_FACING);
            if(!canPlaceSidePortal(l,pos,facing))return ItemInteractionResult.FAIL;
            if(!l.isClientSide){placePortalSide(l,pos,ice,facing);}
            return ItemInteractionResult.sidedSuccess(l.isClientSide);
        }
    }
    static final class Arena extends SavedData{
        boolean entryBuilt; BlockPos entryPos; BlockPos pendingEntry;
        boolean shrineRequested; // Session-only, like pendingEntry.
        final Set<String> spawnedSectors=new HashSet<>();
        @Override public CompoundTag save(CompoundTag n,HolderLookup.Provider r){
            n.putBoolean("EntryBuilt",entryBuilt);
            if(entryPos!=null)n.putLong("EntryPos",entryPos.asLong());
            var list=new net.minecraft.nbt.ListTag();
            for(String s:spawnedSectors)list.add(net.minecraft.nbt.StringTag.valueOf(s));
            n.put("BossSectors",list);
            return n;
        }
        static Arena load(CompoundTag n,HolderLookup.Provider r){
            var a=new Arena();
            a.entryBuilt=n.getBoolean("EntryBuilt");
            if(n.contains("EntryPos"))a.entryPos=BlockPos.of(n.getLong("EntryPos"));
            var list=n.getList("BossSectors",8);
            for(int i=0;i<list.size();i++)a.spawnedSectors.add(list.getString(i));
            return a;
        }
    }
    private static int sectorOffset(int cx,int cz,int salt){
        long h=cx*341873128712L ^ cz*132897987541L ^ salt*918273645L;
        h^=(h>>>30);h*=0xbf58476d1ce4e5b9L;h^=(h>>>27);
        return (int)(Math.floorMod(h,BOSS_MAX_JITTER*2L+1L)-BOSS_MAX_JITTER);
    }
    public static BlockPos bossCenterForSector(int cx,int cz){
        return new BlockPos(cx*BOSS_GRID_SPACING+sectorOffset(cx,cz,1),72,cz*BOSS_GRID_SPACING+sectorOffset(cx,cz,2));
    }
    public static int[] nearestBossSector(BlockPos from){
        int scx=Math.round((float)from.getX()/BOSS_GRID_SPACING);
        int scz=Math.round((float)from.getZ()/BOSS_GRID_SPACING);
        int bestX=1,bestZ=0;double bestDist=Double.MAX_VALUE;
        for(int dx=-1;dx<=1;dx++)for(int dz=-1;dz<=1;dz++){
            int cx=scx+dx,cz=scz+dz;
            if(cx==0&&cz==0)continue;
            BlockPos c=bossCenterForSector(cx,cz);
            double d=Math.hypot(from.getX()-c.getX(),from.getZ()-c.getZ());
            if(d<bestDist){bestDist=d;bestX=cx;bestZ=dz+scz;}
        }
        return new int[]{bestX,bestZ};
    }
    public static BlockPos nearestBossCenter(BlockPos from){
        int[] sec=nearestBossSector(from);
        return bossCenterForSector(sec[0],sec[1]);
    }
    public static BlockPos ensureBossSectorAt(ServerLevel target,int cx,int cz,boolean ice){
        if(!isEra(target)||(cx==0&&cz==0))return null;
        var arena=target.getDataStorage().computeIfAbsent(new SavedData.Factory<>(Arena::new,Arena::load),"dinoworld_arena");
        String key=cx+","+cz;
        BlockPos raw=bossCenterForSector(cx,cz);
        // The 65x65 arena also updates the blocks immediately outside its perimeter.
        if (!DestinationChunks.around(target, raw, 33)) return null;
        BlockPos ground=target.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,raw);
        ChunkPos bossChunk=new ChunkPos(ground);
        target.getChunkSource().addRegionTicket(TicketType.PORTAL,bossChunk,2,ground);
        if(!arena.spawnedSectors.contains(key)){
            buildArena(target,ground,ice);
            var boss=(ice?ALPHA:TYRANT).get().spawn(target,ground,MobSpawnType.EVENT);
            if(boss!=null){arena.spawnedSectors.add(key);arena.setDirty();}
        }
        return ground;
    }
    private static void buildLandingPad(ServerLevel target,BlockPos entry,boolean ice){
        placeAncientTemplate(target,entry.offset(-12,-3,-12),
                ice?"glacial_arrival_shrine":"mesozoic_arrival_shrine");
        placePortal(target,entry.offset(2,0,-1),ice,Direction.WEST);
    }
    private static ResourceKey<Level> eraKey(boolean ice){
        return ResourceKey.create(Registries.DIMENSION,DinoWorld.id(ice?"ice_age_era":"dinosaur_era"));
    }
    private static Arena arenaData(ServerLevel target) {
        return target.getDataStorage().computeIfAbsent(new SavedData.Factory<>(Arena::new,Arena::load),"dinoworld_arena");
    }
    private static Arena prepareEntry(ServerLevel target,boolean ice){
        var arena=arenaData(target);
        if (arena.entryPos == null && arena.pendingEntry == null) {
            var biome = ResourceKey.create(Registries.BIOME, DinoWorld.id(ice ? "mammoth_steppe" : "cycad_lowlands"));
            var origin = new BlockPos(8, 70, 8);
            var near = target.findClosestBiome3d(b -> b.is(biome), origin, 400, 48, 64);
            arena.pendingEntry = near == null ? origin : near.getFirst();
        }
        var location=arena.entryPos==null ? arena.pendingEntry : arena.entryPos;
        boolean ready=DestinationChunks.around(target,location,16);
        // The manager caches the decoded template. Start terrain work first, then
        // read the shrine while the chunks are being prepared, before contact.
        if(ice && !ready && !arena.entryBuilt && !arena.shrineRequested) {
            target.getStructureManager().get(DinoWorld.id("glacial_arrival_shrine"));
            arena.shrineRequested=true;
        }
        return ready ? arena : null;
    }
    private static BlockPos ensureLanding(ServerLevel target,Arena arena,boolean ice){
        if(arena.entryPos==null){
            arena.entryPos=target.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,arena.pendingEntry);
            arena.pendingEntry=null;
            arena.setDirty();
        }
        if(!arena.entryBuilt){
            buildLandingPad(target,arena.entryPos,ice);
            arena.entryBuilt=true;
            arena.setDirty();
        }
        return arena.entryPos;
    }

    private static void travel(ServerPlayer p,boolean ice){
        var key=eraKey(ice);
        var n=p.getPersistentData();
        boolean returning=isEra(p.level());
        var target=returning?p.server.getLevel(ResourceKey.create(Registries.DIMENSION,net.minecraft.resources.ResourceLocation.parse(n.getString("DwReturnWorld").isEmpty()?"minecraft:overworld":n.getString("DwReturnWorld")))):p.server.getLevel(key);
        if(target==null)return;
        BlockPos dest;
        if (returning) {
            var origin = n.contains("DwReturnPos") ? BlockPos.of(n.getLong("DwReturnPos")) : target.getSharedSpawnPos();
            var landing = DestinationChunks.landingFor(p, target, origin, 5, 4);
            if (landing.isEmpty()) return;
            dest = landing.get();
        }
        else{
            var arena=prepareEntry(target,ice);
            if(arena==null){
                DestinationChunks.waiting(p);
                return;
            }
            var entry=ensureLanding(target,arena,ice);
            target.getChunkSource().addRegionTicket(TicketType.PORTAL,new ChunkPos(entry),1,entry);
            n.putString("DwReturnWorld",p.level().dimension().location().toString());
            n.putLong("DwReturnPos",p.blockPosition().asLong());
            dest=entry;
        }
        p.setPortalCooldown(100);
        p.teleportTo(target,dest.getX()+.5,dest.getY(),dest.getZ()+.5,p.getYRot(),0);
        // getOnPos() would otherwise load the old floor coordinates in the new dimension.
        if(p.level()==target)p.setOnGround(false);
    }
    private static void buildArena(ServerLevel target,BlockPos ground,boolean ice){
        placeAncientTemplate(target,ground.offset(-32,-3,-32),
                ice?"mammoth_ancient_arena":"tyrant_ancient_arena");
    }
    // The 25 x 25 x 33 clearance volume is mostly empty on the steppe.
    // Do clear obstacles, ice and water. Skip only exact air-to-air writes.
    private static final BlockIgnoreProcessor SKIP_EMPTY_AIR=new BlockIgnoreProcessor(List.of()) {
        @Override public StructureBlockInfo process(LevelReader level,BlockPos origin,BlockPos pivot,
                StructureBlockInfo original,StructureBlockInfo placed,StructurePlaceSettings settings,
                StructureTemplate template) {
            return placed.state().is(Blocks.AIR) && level.getBlockState(placed.pos()).is(Blocks.AIR)
                    ? null : placed;
        }
    };

    private static void placeAncientTemplate(ServerLevel target,BlockPos origin,String name){
        var id=DinoWorld.id(name);
        var template=target.getStructureManager().get(id).orElseThrow(
            ()->new IllegalStateException("Missing ancient structure "+id));
        var settings=new StructurePlaceSettings()
                .setIgnoreEntities(true);
        // The ice shrine has thousands of blocks. Avoid propagating intermediate
        // shapes for every write. StructureTemplate still updates edges and does
        // its final neighbour pass because settings.knownShape remains false.
        int flags=Block.UPDATE_CLIENTS;
        if(name.equals("glacial_arrival_shrine")){
            settings.addProcessor(SKIP_EMPTY_AIR);
            flags|=Block.UPDATE_KNOWN_SHAPE;
        }
        if(!template.placeInWorld(target,origin,origin,settings,target.random,flags)){
            throw new IllegalStateException("Could not place ancient structure "+id);
        }
    }
}
