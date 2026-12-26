from pathlib import Path
import os, shutil, re

src = Path("upstream")
app = src / "app"
main = app / "src/main"
def edit(path, old, new):
    data = path.read_text(encoding="utf-8")
    assert data.count(old) == 1, (path, old)
    path.write_text(data.replace(old,new), encoding="utf-8")

gradle = app / "build.gradle.kts"
edit(gradle,'    defaultConfig {','    defaultConfig {\n        ndk { abiFilters.add("arm64-v8a") }')
edit(gradle,'applicationId = "com.librestatic.lightforge"','applicationId = "fr.imad.galerie"')
edit(gradle,'versionName = "1.0.2"',f'versionName = "1.0.{int(os.environ["GITHUB_RUN_NUMBER"])+1}"')
for option in ["isMinifyEnabled","isShrinkResources"]:
    edit(gradle,option+" = true",option+" = false")
for path in (src/"core").glob("*/build.gradle.kts"):
    if "27.1.12297006" in path.read_text(encoding="utf-8"):
        edit(path,"27.1.12297006","27.3.13750724")
for path in (main/"res").glob("values*/strings.xml"):
    data = path.read_text(encoding="utf-8")
    data = re.sub(r'(<string name="app_(?:full_)?name"[^>]*>)[^<]*',r'\1Galerie Imad',data)
    path.write_text(data.replace("Lightforge Studio","Galerie Imad"),encoding="utf-8")
for icon in Path(".").glob("ic_launcher_*.xml"):
    shutil.copy(icon,main/"res/drawable")
edit(main/"AndroidManifest.xml",'<uses-permission android:name="android.permission.INTERNET" />','<uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />')
edit(main/"res/xml/file_paths.xml",'</paths>','<cache-path name="updates" path="updates/" />\n</paths>')
k = main/"kotlin/com/librestatic/lightforge"
edit(k/"AboutContent.kt","            Image(","            GalerieUpdateButton()\n            Image(")
shutil.copy("GalerieUpdate.kt",k)

# Recherche : sélection limitée à la requête active et défilement rapide.
mod = src/"feature/search"
edit(mod/"build.gradle.kts", '    implementation(project(":core:designsystem"))', '    implementation(project(":core:designsystem"))\n    implementation(libs.androidx.activity.compose)')
s = next((mod/"src/main").rglob("SearchContent.kt"))
edit(s,'import androidx.compose.foundation.Image', '''import androidx.compose.foundation.Image
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.gestures.detectVerticalDragGestures
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.IntOffset
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.onLongClick
import kotlinx.coroutines.launch''')
edit(s,'    onDeleteDetectedContent: () -> Unit,','''    onDeleteDetectedContent: () -> Unit,
    onTrashHits: (List<MediaSearchHit>) -> Unit = {},''')
edit(s,'            else -> SearchResultsGrid(','''            else -> SearchResultsGrid(
                query = query,
                onTrashHits = onTrashHits,''')
edit(s,'private fun SearchResultsGrid(','''private fun SearchResultsGrid(
    query: String,
    onTrashHits: (List<MediaSearchHit>) -> Unit,''')
edit(s,'    val gridState = rememberLazyGridState()', '''    val gridState = rememberLazyGridState()
    val focus = LocalFocusManager.current
    var selecting by remember(query) { mutableStateOf(false) }
    var allPages by remember(query) { mutableStateOf(false) }
    var chosen by remember(query) { mutableStateOf(emptySet<String>()) }
    var confirming by remember(query) { mutableStateOf(false) }
    fun id(h: MediaSearchHit) = "${h.key.volumeName}:${h.key.mediaStoreId}"
    fun reset() {
        selecting = false
        allPages = false
        chosen = emptySet()
        confirming = false
    }
    fun toggle(h: MediaSearchHit) {
        focus.clearFocus()
        selecting = true
        if (!allPages) {
            val value = id(h)
            chosen = if (value in chosen) chosen - value else chosen + value
        }
    }
    androidx.activity.compose.BackHandler(enabled = selecting) { reset() }
    LaunchedEffect(query) { gridState.scrollToItem(0) }
    LaunchedEffect(allPages, loading, terminal, hits.size) {
        if (allPages && !loading) {
            if (terminal) {
                chosen = hits.mapTo(mutableSetOf()) { id(it) }
                allPages = false
            } else onLoadMore()
        }
    }
    val picked = remember(chosen, hits) { hits.filter { id(it) in chosen } }
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween) {
        if (!selecting) {
            Text("Résultats · " + hits.size + if (terminal) "" else "+", style = MaterialTheme.typography.labelLarge)
            TextButton(onClick = { focus.clearFocus(); selecting = true }) { Text("Sélectionner") }
        } else {
            TextButton(onClick = { reset() }) { Text("Annuler") }
            if (allPages) {
                Text("Chargement… " + hits.size, style = MaterialTheme.typography.labelMedium)
            } else {
                val full = terminal && picked.size == hits.size
                TextButton(onClick = {
                    if (full) chosen = emptySet() else allPages = true
                }, modifier = Modifier.weight(1f)) {
                    Text(if (full) "Tout désélectionner" else "Tout sélectionner", style = MaterialTheme.typography.labelMedium)
                }
                TextButton(enabled = picked.isNotEmpty(), onClick = { confirming = true }) {
                    Icon(GalleryIcons.Trash, "Mettre à la corbeille")
                    Text(" " + picked.size)
                }
            }
        }
    }
    if (confirming) AlertDialog(
        onDismissRequest = { confirming = false },
        title = { Text("Mettre à la corbeille ?") },
        text = { Text("Éléments sélectionnés dans cette recherche : " + picked.size) },
        confirmButton = {
            TextButton(enabled = picked.isNotEmpty(), onClick = {
                val targets = picked.toList()
                reset()
                onTrashHits(targets)
            }) { Text("Mettre à la corbeille", color = MaterialTheme.colorScheme.error) }
        },
        dismissButton = { TextButton(onClick = { confirming = false }) { Text("Annuler") } },
    )''')
edit(s,'                SearchResultCard(hit, thumbnailLoader, thumbnailSizePx, isArchived(hit)) { onHit(hit) }','''                SearchResultCard(hit, thumbnailLoader, thumbnailSizePx, isArchived(hit),
                    selecting, allPages || id(hit) in chosen, { toggle(hit) }) {
                    if (selecting) toggle(hit) else onHit(hit)
                }''')
edit(s, '    archived: Boolean,\n    onClick: () -> Unit,','''    archived: Boolean,
    selecting: Boolean,
    marked: Boolean,
    onHold: () -> Unit,
    onClick: () -> Unit,''')
edit(s, '        Modifier.clickable(onClick = onClick).clearAndSetSemantics {','''        Modifier.then(if (marked) Modifier.border(3.dp, MaterialTheme.colorScheme.primary, MaterialTheme.shapes.medium) else Modifier)
            .combinedClickable(onClick = onClick, onLongClick = onHold).clearAndSetSemantics {
            if (selecting) selected = marked
            onLongClick("Sélectionner") { onHold(); true }''')
edit(s, '            MediaTileBadges(','''            if (selecting) {
                Box(Modifier.align(Alignment.TopEnd).padding(6.dp).size(26.dp)
                    .background(if (marked) MaterialTheme.colorScheme.primary else Color.Black.copy(alpha = 0.45f),
                        androidx.compose.foundation.shape.CircleShape)
                    .border(2.dp, Color.White, androidx.compose.foundation.shape.CircleShape),
                    contentAlignment = Alignment.Center) {
                    if (marked) Text("✓", color = MaterialTheme.colorScheme.onPrimary)
                }
            }
            MediaTileBadges(''')
edit(s,'        if (thumbnailLoader != null) {','''        if (gridState.canScrollForward || gridState.canScrollBackward || !terminal) {
            val scope = rememberCoroutineScope()
            val bottom = galleryBottomContentPadding(GallerySpacing.Lg)
            BoxWithConstraints(Modifier.align(Alignment.CenterEnd).fillMaxHeight().width(32.dp)
                .padding(bottom = bottom)) {
                val track = (constraints.maxHeight - with(LocalDensity.current) { 48.dp.roundToPx() }).coerceAtLeast(1)
                val total = hits.size
                val visible = gridState.layoutInfo.visibleItemsInfo.size.coerceAtLeast(columns)
                val last = (total - visible).coerceAtLeast(1)
                val fraction = if (!gridState.canScrollForward) 1f else
                    (gridState.firstVisibleItemIndex.toFloat() / last).coerceIn(0f,1f)
                Box(Modifier.align(Alignment.CenterEnd).padding(end = 5.dp).width(3.dp).fillMaxHeight()
                    .background(MaterialTheme.colorScheme.outline.copy(alpha = 0.35f)))
                Box(Modifier.fillMaxSize().pointerInput(total, track) {
                    fun seek(y: Float) {
                        val pos = ((y - 24.dp.toPx()) / track).coerceIn(0f, 1f)
                        val index = (pos * (total - 1)).toInt()
                        scope.launch { gridState.scrollToItem(index) }
                    }
                    detectVerticalDragGestures(onDragStart = { seek(it.y) }) { change, _ ->
                        change.consume()
                        seek(change.position.y)
                    }
                }) {
                    Box(Modifier.align(Alignment.TopEnd).offset { IntOffset(0, (fraction * track).toInt()) }
                        .width(13.dp).height(48.dp)
                        .background(MaterialTheme.colorScheme.primary, androidx.compose.foundation.shape.CircleShape))
                }
            }
        }
        if (thumbnailLoader != null) {''')
edit(k/"ProductionGalleryApp.kt","                            onLoadMore = viewModel::loadMoreSearch,",'''                            onLoadMore = viewModel::loadMoreSearch,
                            onTrashHits = { selected ->
                                runDestructive { viewModel.trashSearchHits(selected) }
                            },''')
edit(k/"GalleryViewModel.kt",'    fun openSearchHit(hit: MediaSearchHit) {','''    fun trashSearchHits(selected: List<MediaSearchHit>) {
        val current = mutableSearch.value.hits.associateBy { it.key }
        val targets = selected.distinctBy { it.key }.mapNotNull { item ->
            current[item.key]?.takeIf { it.generationModified == item.generationModified }
                ?.let { MediaActionTarget(it.key, it.kind) }
        }
        if (targets.isNotEmpty() && targets.size == selected.size)
            beginTargetsAction(targets, MediaAction.Trash(true))
    }

    fun openSearchHit(hit: MediaSearchHit) {''')

def source(name):
    files=[f for f in src.rglob(name) if "/src/main/" in f.as_posix()]
    assert len(files)==1, files
    return files[0]
idx=source("MediaSearchIndex.kt")
edit(source("LocalSearchSession.kt"),"const val Version = 5L","const val Version = 6L")
anchor="internal fun MediaSearchDocument.genericDocument(): GenericDocument ="
edit(idx,anchor,anchor+'''
    withGalerieTags().indexedDocument()

private fun MediaSearchDocument.withGalerieTags(): MediaSearchDocument {
    val extra = galerieTags(ocrText)
    return if (extra.isEmpty()) this else copy(canonicalLabels = (canonicalLabels + extra).distinct())
}

private fun MediaSearchDocument.indexedDocument(): GenericDocument =''')
with idx.open("a",encoding="utf-8") as out:
    out.write(r'''
private val galerieMarks = Regex("\\p{M}+")
private val galerieBreaks = Regex("[^a-z0-9]+")
private fun galerieTags(raw: String?): List<String> {
    if (raw.isNullOrBlank()) return emptyList()
    val ascii = java.text.Normalizer.normalize(raw.lowercase(java.util.Locale.ROOT), java.text.Normalizer.Form.NFD)
    val words = " " + galerieBreaks.replace(galerieMarks.replace(ascii, ""), " ") + " "
    fun has(vararg hints: String) = hints.any { words.contains(" " + it + " ") }
    val tags = linkedSetOf<String>()
    fun tag(vararg values: String) { tags.addAll(values.toList()) }
    when {
        has("carte nationale d identite","carte d identite","identity card") -> tag("document","identité","identite","cni","carte")
        has("titre de sejour","carte de sejour") -> tag("document","séjour","sejour")
        has("permis de conduire","driving licence") -> tag("document","permis")
        has("passeport","passport") && has("nationalite","nationality","nom","surname") -> tag("document","passeport")
        has("ordonnance","prescription medicale") && has("mg","ml","docteur","dr","rpps","comprime","comprimes","pharmacie","traitement","posologie") -> tag("document","ordonnance","santé","sante")
        has("bulletin de paie","bulletin de salaire") -> tag("document","salaire","paie")
        has("facture","invoice") && has("total","ttc","tva","montant","a payer","echeance","ht","eur") -> {
            tag("document","facture")
            if (has("edf","electricite")) tag("électricité","electricite")
            if (has("edf")) tag("edf")
            if (has("gaz naturel")) tag("gaz")
        }
        has("releve d identite bancaire") && has("iban","bic") -> tag("document","banque","rib")
        has("quittance de loyer") -> tag("document","loyer","logement")
        has("avis d impot","avis d imposition") -> tag("document","impots","impôts")
        has("ticket de caisse") -> tag("document","ticket","achat")
    }
    if ("document" !in tags) {
        val gold = has("xauusd","xau usd")
        val broker = has("metatrader","metatrader4","metatrader5","tradingview","mt4","mt5")
        val crypto = has("btcusdt","btcusd","ethusdt","btc usdt","btc usd")
        if (gold || crypto || broker || has("eurusd","gbpusd","usdjpy") ||
            (has("buy","sell","achat","vente") && has("stop loss","take profit","spread","leverage"))) {
            tag("trading")
            if (gold) tag("xauusd","or")
            if (crypto) tag("crypto")
            if (has("metatrader","metatrader4","metatrader5","mt4","mt5")) tag("metatrader")
            if (has("m1","m5","m15","m30","h1","h4","d1","candles")) tag("graphique")
        }
    }
    return tags.toList()
}
''')

p=k/"ProductionGalleryApp.kt"
g=k/"GalleryViewModel.kt"
timeline=source("PagedPhotosTimeline.kt")
edit(source("PhotosHeaderSettings.kt"),"PhotosSort.Largest -> copy(sort = LibrarySort.Size, ascending = false)","PhotosSort.Largest -> copy(sort = LibrarySort.Size, ascending = false, grouping = LibraryGrouping.None)")
anchor="""        if (isVideo) {
            VideoDurationBadge("""
edit(timeline,anchor,'''        if (entry.value.sizeBytes > 0L && stack == null && !entry.value.isHiddenOverlay) {
            androidx.compose.material3.Surface(
                modifier = Modifier.align(Alignment.BottomStart).padding(start = 4.dp, bottom = if (isVideo) 26.dp else 4.dp),
                shape = GalleryShapes.Badge,
                color = androidx.compose.ui.graphics.Color.Black.copy(alpha = 0.72f),
            ) {
                androidx.compose.material3.Text(
                    android.text.format.Formatter.formatShortFileSize(androidx.compose.ui.platform.LocalContext.current, entry.value.sizeBytes),
                    color = androidx.compose.ui.graphics.Color.White,
                    style = MaterialTheme.typography.labelSmall,
                    modifier = Modifier.padding(horizontal = 4.dp),
                    maxLines = 1,
                )
            }
        }
'''+anchor)
edit(source("LibraryDao.kt"),"interface LibraryDao {",'''interface LibraryDao {
    @Query("SELECT COALESCE(sizeBytes, 0) FROM media_items WHERE volumeName=:volume AND mediaStoreId IN (:ids)")
    suspend fun galerieSizes(volume: String, ids: List<Long>): List<Long>
''')
anchor="    private suspend fun selectedKeys(): List<MediaKey>"
edit(g,anchor,'''    suspend fun selectionWeight(expected: Long): String = withContext(Dispatchers.IO) {
        val active = runtime.value ?: return@withContext ""
        val dao = active.database.libraryDao()
        val keys = selectedKeys()
        if (keys.size.toLong() != expected) return@withContext "Taille indisponible"
        var total = 0L
        for ((volume, entries) in keys.groupBy { it.volumeName }) {
            for (batch in entries.chunked(400)) {
                val sizes = dao.galerieSizes(volume, batch.map { it.mediaStoreId })
                if (sizes.size != batch.size || sizes.any { it <= 0L }) return@withContext "Taille indisponible"
                total += sizes.sum()
            }
        }
        android.text.format.Formatter.formatFileSize(getApplication<Application>(), total)
    }

'''+anchor)
anchor="    val selectionCount by viewModel.selectionCount.collectAsState()"
edit(p,anchor,anchor+'''
    val selectionSize by produceState("", selection, selectionCount) {
        value = ""
        if (selectionCount > 0L) {
            kotlinx.coroutines.delay(180)
            value = try { viewModel.selectionWeight(selectionCount) }
                catch (cancel: kotlinx.coroutines.CancellationException) { throw cancel }
                catch (_: Exception) { "Taille indisponible" }
        }
    }''')
edit(p,"else -> SelectionActions(","else -> SelectionActions(\n                            selectionSize = selectionSize,")
edit(p,"private fun SelectionActions(","private fun SelectionActions(\n    selectionSize: String,")
anchor="        // The creation the user came to make sits above the bar"
edit(p,anchor,'''        if (selectionSize.isNotBlank()) androidx.compose.material3.Text(selectionSize, style = androidx.compose.material3.MaterialTheme.typography.labelMedium)
'''+anchor)

anchor="                verifiedRuntime = active\n                Log.i(LibraryLogTag, \"Invalidating timeline"
edit(g,anchor,'''                if (mutableLocalAnalysisSwitches.value.isActive(LocalAnalysisFeature.Content)) {
                    contentAnalysisTasks.forEach { task ->
                        val state = mlScheduler.controlState(task)
                        if (state.consentGranted && !state.paused && !state.requested) {
                            if (verifiedRuntime !== active) mlScheduler.enqueue(task, MlRunMode.FullLibrary)
                            else if (changedItems > 0L || reconcileUnobservedChanges) mlScheduler.enqueue(task, MlRunMode.Recent)
                        }
                    }
                }
'''+anchor)
anchor="    private fun runContentAnalysis(enabled: Boolean) {"
start=g.read_text(encoding="utf-8").index(anchor)
data=g.read_text(encoding="utf-8")
part=data[start:data.index("mutableDetectedContentEnabled.value = true",start)]
edit(g,part,part.replace("MlRunMode.Recent","MlRunMode.FullLibrary"))

drag=source("MediaSelection.kt")
edit(drag,'''    enabled: Boolean = true,
): Modifier = composed {
    val currentItemAtIndex''','''    enabled: Boolean = true,
    swipeWhenSelecting: Boolean = false,
    gridInset: androidx.compose.ui.unit.Dp = 0.dp,
): Modifier = composed {
    val insetPx = with(LocalDensity.current) { gridInset.roundToPx() }
    val currentInset by rememberUpdatedState(insetPx)
    val allowSwipe by rememberUpdatedState(swipeWhenSelecting)
    val currentItemAtIndex''')
edit(drag,'''                val held = awaitLongPressOrCancellation(down.id) ?: return@awaitEachGesture
                val index = indexAt(held.position) ?: return@awaitEachGesture''','''                val index = indexAt(down.position) ?: return@awaitEachGesture
                if (currentItemAtIndex(index) == null) return@awaitEachGesture
                var held = down
                val accepted = withTimeoutOrNull(minOf(300L, viewConfiguration.longPressTimeoutMillis)) {
                    var take = false
                    while (true) {
                        val event = awaitPointerEvent(PointerEventPass.Initial)
                        val move = event.changes.singleOrNull() ?: break
                        if (move.id != down.id || !move.pressed || move.isConsumed) break
                        held = move
                        val delta = move.position - down.position
                        if (delta.getDistance() > viewConfiguration.touchSlop) {
                            val horizontal = kotlin.math.abs(delta.x) > kotlin.math.abs(delta.y)
                            take = move.uptimeMillis - down.uptimeMillis >= 160L || (allowSwipe && horizontal)
                            if (take) move.consume()
                            break
                        }
                    }
                    take
                }
                if (accepted == false) return@awaitEachGesture''')
edit(drag,'''                paintThrough(index)
                restartAutoScroll(held.position)''','''                paintThrough(index)
                indexAt(held.position)?.let(::paintThrough)
                if (accepted == true) restartAutoScroll(held.position)''')
edit(drag,'if (change.isConsumed) break','if (change.isConsumed || event.changes.size > 1) break')
edit(timeline,'.lazyGridDragSelection(','.lazyGridDragSelection(\n                gridInset = horizontalPadding,\n                swipeWhenSelecting = selectionMode,')
edit(s,'import androidx.compose.foundation.combinedClickable','import com.librestatic.lightforge.core.designsystem.lazyGridDragSelection')
edit(s,'.combinedClickable(onClick = onClick, onLongClick = onHold)', '.clickable(onClick = onClick)')
edit(s,'modifier = Modifier.fillMaxSize().testTag(SEARCH_RESULTS_GRID_TEST_TAG),','''modifier = Modifier.fillMaxSize().testTag(SEARCH_RESULTS_GRID_TEST_TAG)
                .lazyGridDragSelection(
                    state = gridState,
                    enabled = !allPages && !confirming,
                    swipeWhenSelecting = selecting,
                    itemAtIndex = { hits.getOrNull(it) },
                    itemKey = { it.key },
                    isSelected = { id(it) in chosen },
                    onSelectionChange = { hit, mark ->
                        if (!selecting) focus.clearFocus()
                        selecting = true
                        val key = id(hit)
                        chosen = if (mark) chosen + key else chosen - key
                    },
                ),''')

edit(drag,'val down = awaitFirstDown(requireUnconsumed = false)','val down = awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)')
edit(drag,'''            fun indexAt(position: Offset): Int? =
                state.layoutInfo.visibleItemsInfo''','''            fun indexAt(finger: Offset): Int? {
                val layout = state.layoutInfo
                val position = Offset(finger.x - currentInset, finger.y + layout.viewportStartOffset)
                return layout.visibleItemsInfo''')
edit(drag,'''                    ?.index

            fun paintIndex''','''                    ?.index
            }

            fun paintIndex''')
edit(drag,'24.dp.toPx()', '10.dp.toPx()')
route=source("LibraryPhotosRoute.kt")
data=route.read_text(encoding="utf-8")
hint=data[data.index("        // The stack hint shows once"):data.index("        val showFilterBar =")]
edit(route,hint,'''        // A temporary row here would move the grid during a long press.
        var selectionHintShown by rememberSaveable { mutableStateOf(false) }
        val hintContext = androidx.compose.ui.platform.LocalContext.current
        LaunchedEffect(selectionMode) {
            if (selectionMode && !selectionHintShown) {
                selectionHintShown = true
                android.widget.Toast.makeText(hintContext, R.string.timeline_stack_selection_hint, android.widget.Toast.LENGTH_SHORT).show()
            }
        }
''')

for condition in ["showStatusCards","!wideToolbar && showStatusCards"]:
    edit(route, "if ("+condition+") LibraryIndexStatus(", "if ("+condition+" && presentationState != LibraryUiState.Ready) LibraryIndexStatus(")
edit(route,'    onOpenSettings: () -> Unit = {},','''    onOpenSettings: () -> Unit = {},
    onOpenBin: () -> Unit = {},
    onCheckVersion: () -> Unit = {},
    onLogoHold: () -> Unit = {},''')
edit(route,'import androidx.compose.foundation.Image\n','import androidx.compose.foundation.Image\nimport androidx.compose.foundation.combinedClickable\n')
edit(route,'            AssistChip(\n                onClick = onOpenDeviceFolders,','''            Image(
                painter = androidx.compose.ui.res.painterResource(R.drawable.imad_mark),
                contentDescription = "Galerie Imad",
                modifier = Modifier.size(44.dp).combinedClickable(onClick = onOpenDeviceFolders, onLongClick = onLogoHold),
            )
            AssistChip(
                onClick = onOpenDeviceFolders,''')
edit(route,'                PhotosOverflowMenu(','                PhotosOverflowMenu(onOpenBin, onCheckVersion,')
edit(route,'private fun PhotosOverflowMenu(','private fun PhotosOverflowMenu(onOpenBin: () -> Unit, onCheckVersion: () -> Unit,')
edit(route,'            GalleryMenuItem(\n                text = stringResource(R.string.photos_menu_device_folders),','''            GalleryMenuItem(text = "Corbeille", icon = GalleryIcons.Trash,
                onClick = { expanded = false; onOpenBin() })
            GalleryMenuItem(text = "Mise à jour", icon = GalleryIcons.Download,
                onClick = { expanded = false; onCheckVersion() })
            GalleryMenuDivider()
            GalleryMenuItem(
                text = stringResource(R.string.photos_menu_device_folders),''')
edit(p,'                        onOpenSettings = { route = SurfaceRoute.Settings },','''                        onOpenSettings = { route = SurfaceRoute.Settings },
                        onOpenBin = { route = SurfaceRoute.Trash },
                        onCheckVersion = { showImadUpdate = true },
                        onLogoHold = { imadDoor.launch(android.content.Intent(context, ImadDoor::class.java)) },''')
edit(p,'    var pendingRequestId by rememberSaveable','''    val imadDoor = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.StartActivityForResult()
    ) { if (it.resultCode == Activity.RESULT_OK) route = SurfaceRoute.PrivateAlbum }
    var showImadUpdate by rememberSaveable { mutableStateOf(false) }
    if (showImadUpdate) androidx.compose.material3.AlertDialog(
        onDismissRequest = { showImadUpdate = false }, title = { Text("Mise à jour") },
        text = { Column { GalerieUpdateButton(autoStart = true) } },
        confirmButton = { androidx.compose.material3.TextButton(onClick = { showImadUpdate = false }) { Text("Fermer") } },
    )
    var pendingRequestId by rememberSaveable''')
up=k/"GalerieUpdate.kt"
edit(up,'internal fun GalerieUpdateButton() {','internal fun GalerieUpdateButton(autoStart: Boolean = false) {')
edit(up,'    Button(enabled = !busy && pending == null, onClick = {','    fun checkNow() {')
edit(up,'    }) { Text("Rechercher une mise à jour") }','''    }
    LaunchedEffect(Unit) { if (autoStart) checkNow() }
    Button(enabled = !busy && pending == null, onClick = ::checkNow) { Text("Rechercher une mise à jour") }''')
edit(p,'''                        privateAlbumLabel = stringResource(R.string.m6_private_album),
                        onPrivateAlbumClick = { route = SurfaceRoute.PrivateAlbum },''','''                        privateAlbumLabel = null,
                        onPrivateAlbumClick = null,''')
edit(p,'onMoveToPrivate = onMoveToPrivate.takeUnless { trashContext },','onMoveToPrivate = null,')
edit(s,'    var showDetectedContent by rememberSaveable','''    val historyContext = androidx.compose.ui.platform.LocalContext.current
    val historyPrefs = remember { historyContext.getSharedPreferences("recent_search_v1", 0) }
    var recent by remember { mutableStateOf(runCatching {
        val data = org.json.JSONArray(historyPrefs.getString("items","[]") ?: "[]")
        List(data.length()) { data.getString(it) }
    }.getOrDefault(emptyList<String>())) }
    fun saveHistory(items: List<String>) {
        recent = items.take(20)
        historyPrefs.edit().putString("items", org.json.JSONArray(recent).toString()).apply()
    }
    fun rememberSearch(term: String) {
        val q = term.trim()
        if (q.isNotEmpty()) saveHistory(listOf(q) + recent.filterNot { it.equals(q,true) })
    }
    var showDetectedContent by rememberSaveable''')
edit(s,'                    onSearch()','''                    rememberSearch(it)
                    onQueryChange(it)
                    onSearch()''')
edit(s,'        if (query.isBlank()) {\n            SearchDiscovery(','''        if (query.isBlank() && recent.isNotEmpty()) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Recherches récentes", modifier = Modifier.weight(1f), style = MaterialTheme.typography.titleSmall)
                TextButton(onClick = { saveHistory(emptyList()) }) { Text("Tout effacer") }
            }
            LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                items(recent, key = { it }) { term ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        androidx.compose.material3.OutlinedButton(onClick = {
                            rememberSearch(term)
                            pendingEchoes.clear()
                            onQueryChange(term)
                            onSearch()
                            focusManager.clearFocus()
                        }) { Text(term, maxLines = 1) }
                        androidx.compose.material3.IconButton(onClick = { saveHistory(recent - term) }) {
                            Icon(GalleryIcons.Trash, "Oublier " + term)
                        }
                    }
                }
            }
        }
        if (query.isBlank()) {
            SearchDiscovery(''')
edit(s,'                onTrashHits = onTrashHits,','                onTrashHits = { rememberSearch(query); onTrashHits(it) },')
edit(s,'''                reset()
                onTrashHits(targets)''','''                confirming = false
                onTrashHits(targets)''')
edit(s,'    val picked = remember(chosen, hits)', '''    LaunchedEffect(hits, loading) {
        if (!loading && !allPages && chosen.isNotEmpty()) {
            val left = chosen.intersect(hits.mapTo(mutableSetOf()) { id(it) })
            if (left.isEmpty()) reset() else chosen = left
        }
    }
    val picked = remember(chosen, hits)''')
edit(g,'''        if (targets.isNotEmpty() && targets.size == selected.size)
            beginTargetsAction(targets, MediaAction.Trash(true))''','''        if (targets.isEmpty() || targets.size != selected.size) {
            galerieNotice("Résultats modifiés. Vérifie la sélection puis réessaie.")
            return
        }
        try {
            beginTargetsAction(targets, MediaAction.Trash(true))
        } catch (_: Exception) {
            galerieNotice("Impossible de demander la mise à la corbeille.")
        }
    }

    private fun galerieNotice(text: String) {
        android.widget.Toast.makeText(getApplication<Application>(), text, android.widget.Toast.LENGTH_LONG).show()''')
edit(g,'        mutableActionLaunches.tryEmit(coordinator.stageChunk(targets))','''        val request = coordinator.stageChunk(targets)
        viewModelScope.launch { mutableActionLaunches.emit(request) }''')
edit(p,'            actionLauncher.launch(IntentSenderRequest.Builder(launch.intentSender).build())','''            try {
                actionLauncher.launch(IntentSenderRequest.Builder(launch.intentSender).build())
            } catch (_: Exception) {
                pendingRequestId = null
                viewModel.onSystemActionResult(launch.requestId, false)
            }''')
edit(g,'            val snapshot = coordinator.onSystemResult(requestId, approved)','''            val snapshot = coordinator.onSystemResult(requestId, approved)
            if (approvedAction is MediaAction.Trash && approvedAction.enabled) {
                val result = snapshot?.progress
                when {
                    !approved -> galerieNotice("Mise à la corbeille annulée ou refusée.")
                    snapshot == null || result == null -> galerieNotice("Impossible de vérifier la mise à la corbeille.")
                    snapshot.phase == com.librestatic.lightforge.core.mediastore.MediaActionPhase.Complete -> {
                        galerieNotice("Éléments mis à la corbeille : " + result.completed +
                            if (result.failed + result.skipped > 0) " · Non confirmés : " + (result.failed + result.skipped) else "")
                    }
                }
            }''')
edit(g,'            if (removals.isNotEmpty() && removedKeys.isNotEmpty()) releasePendingRemovals(removals, removedKeys)','''            if (removals.isNotEmpty() && removedKeys.isNotEmpty()) releasePendingRemovals(removals, removedKeys)
            if (approved && approvedAction is MediaAction.Trash && approvedAction.enabled &&
                snapshot?.phase == com.librestatic.lightforge.core.mediastore.MediaActionPhase.Complete &&
                mutableSearch.value.query.isNotBlank()) search(mutableSearch.value.query)''')

edit(s,'                onHit = onHit,','                onHit = { rememberSearch(query); onHit(it) },')
mark=src/"feature/photos/src/main/res/drawable/imad_mark.xml"
mark.parent.mkdir(exist_ok=True,parents=True)
shutil.copy("ic_launcher_foreground.xml",mark)
edit(main/"AndroidManifest.xml","    </application>",'''        <activity android:name="com.librestatic.lightforge.ImadDoor" android:exported="false"
            android:configChanges="orientation|screenSize|keyboardHidden|smallestScreenSize" />
        <activity android:name="com.librestatic.lightforge.ImadReceive" android:exported="true"
            android:label="Galerie Imad – Importer" android:configChanges="orientation|screenSize|keyboardHidden|smallestScreenSize">
            <intent-filter>
                <action android:name="android.intent.action.SEND"/>
                <action android:name="android.intent.action.SEND_MULTIPLE"/>
                <category android:name="android.intent.category.DEFAULT"/>
                <data android:mimeType="image/*"/>
                <data android:mimeType="video/*"/>
            </intent-filter>
        </activity>
    </application>''')

(k/'ImadDoor.kt').write_text(r'''package com.librestatic.lightforge

import android.app.Activity
import android.content.*
import android.graphics.*
import android.media.MediaDataSource
import android.media.MediaPlayer
import android.net.Uri
import android.os.*
import android.provider.MediaStore
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.view.*
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.result.IntentSenderRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.*
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.input.*
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.contentDescription
import androidx.lifecycle.lifecycleScope
import com.librestatic.lightforge.core.security.PrivateAlbumCrypto as BoxCrypto
import com.librestatic.lightforge.core.security.PrivateSeekableReader
import kotlinx.coroutines.*
import java.io.*
import java.security.*
import java.security.spec.*
import javax.crypto.*
import javax.crypto.spec.*

private const val DEVICE_ALIAS = "galerie.imad.lock.v1"
private fun randomBytes(n: Int) = ByteArray(n).also { SecureRandom().nextBytes(it) }
private fun pinKey(pin: String, salt: ByteArray): SecretKey {
    val spec = PBEKeySpec(pin.toCharArray(), salt, 600000, 256)
    return try { SecretKeySpec(SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded, "AES") }
    finally { spec.clearPassword() }
}
private fun seal(bytes: ByteArray, key: SecretKey): ByteArray {
    val c = Cipher.getInstance("AES/GCM/NoPadding")
    c.init(Cipher.ENCRYPT_MODE, key)
    return c.iv + c.doFinal(bytes)
}
private fun unseal(bytes: ByteArray, key: SecretKey): ByteArray {
    val c = Cipher.getInstance("AES/GCM/NoPadding")
    c.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, bytes, 0, 12))
    return c.doFinal(bytes, 12, bytes.size - 12)
}
private fun deviceKey(create: Boolean): SecretKey {
    val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    (store.getKey(DEVICE_ALIAS, null) as? SecretKey)?.let { return it }
    check(create)
    return KeyGenerator.getInstance("AES", "AndroidKeyStore").run {
        init(KeyGenParameterSpec.Builder(DEVICE_ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256).build())
        generateKey()
    }
}
private fun wrap(mode: Int, key: Key, value: ByteArray): ByteArray {
    val c = Cipher.getInstance("RSA/ECB/OAEPPadding")
    c.init(mode, key, OAEPParameterSpec("SHA-256","MGF1",MGF1ParameterSpec.SHA256,PSource.PSpecified.DEFAULT))
    return c.doFinal(value)
}
private fun File.persist(bytes: ByteArray) = outputStream().use { it.write(bytes); it.fd.sync() }
private class Locker(ctx: Context) {
    val root = File(ctx.noBackupFilesDir,"imad-lock").apply { mkdirs() }
    val config = File(root,"profile")
    private fun profile() = unseal(config.readBytes(), deviceKey(false))
    fun publicKey(): PublicKey {
        val bytes = profile()
        val end = 20 + java.nio.ByteBuffer.wrap(bytes,16,4).int
        return KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(bytes.copyOfRange(20,end)))
    }
    fun open(pin: String, create: Boolean): PrivateKey = synchronized(Locker::class.java) {
        if (create) {
            check(!config.exists() && root.listFiles()?.none { it.isDirectory } == true)
            val pair = KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair()
            val salt = randomBytes(16)
            val publicBytes = pair.public.encoded
            val size = java.nio.ByteBuffer.allocate(4).putInt(publicBytes.size).array()
            val bytes = salt + size + publicBytes + seal(pair.private.encoded, pinKey(pin,salt))
            val temp = File(root,"profile.tmp")
            temp.persist(seal(bytes,deviceKey(true)))
            check(temp.renameTo(config))
        }
        val bytes = profile()
        val clear = unseal(bytes.copyOfRange(20 + java.nio.ByteBuffer.wrap(bytes,16,4).int,bytes.size),pinKey(pin,bytes.copyOfRange(0,16)))
        val privateKey = try { KeyFactory.getInstance("RSA").generatePrivate(PKCS8EncodedKeySpec(clear)) } finally { clear.fill(0) }
        val proof = randomBytes(32)
        check(wrap(Cipher.DECRYPT_MODE,privateKey,wrap(Cipher.ENCRYPT_MODE,publicKey(),proof)).contentEquals(proof))
        privateKey
    }
    fun entries() = root.listFiles().orEmpty().filter { it.isDirectory && it.name.startsWith("item-") }.sortedByDescending { it.lastModified() }
}
private class Source(val folder: File, privateKey: PrivateKey) {
    private val raw = wrap(Cipher.DECRYPT_MODE,privateKey,File(folder,"key").readBytes())
    private val key = SecretKeySpec(raw,0,32,"AES")
    val digest = raw.copyOfRange(32,64)
    val mime = String(raw,64,raw.size-64,Charsets.UTF_8)
    val file = File(folder,"data")
    fun reader() = PrivateSeekableReader.open(file,key,digest)
    fun write(out: OutputStream) { file.inputStream().use { BoxCrypto.decryptStream(it,out,key,digest) } }
}
private class VideoBytes(private val src: PrivateSeekableReader): MediaDataSource() {
    override fun getSize() = src.plaintextBytes
    override fun readAt(position: Long, buffer: ByteArray, offset: Int, size: Int) = src.readAt(position,buffer,offset,size)
    override fun close() { src.close() }
}
private fun image(src: Source, limit: Int): Bitmap? = src.reader().use { reader ->
    fun stream() = object: InputStream() {
        var pos = 0L
        override fun read(b: ByteArray, off: Int, len: Int): Int {
            val n = reader.readAt(pos,b,off,len)
            if (n > 0) pos += n
            return n
        }
        override fun read(): Int {
            val b = ByteArray(1)
            return if (read(b,0,1) < 0) -1 else b[0].toInt() and 255
        }
    }
    val opts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    BitmapFactory.decodeStream(stream(),null,opts)
    opts.inJustDecodeBounds = false
    opts.inSampleSize = 1
    while (maxOf(opts.outWidth,opts.outHeight)/opts.inSampleSize > limit) opts.inSampleSize *= 2
    BitmapFactory.decodeStream(stream(),null,opts)
}
private val previewDispatcher = Dispatchers.IO.limitedParallelism(2)
private fun thumbnail(src: Source): Bitmap? {
    if (!src.mime.startsWith("video/")) return image(src,420)
    return VideoBytes(src.reader()).use { data ->
        val decoder = android.media.MediaMetadataRetriever()
        try {
            decoder.setDataSource(data)
            decoder.getScaledFrameAtTime(0L,android.media.MediaMetadataRetriever.OPTION_CLOSEST_SYNC,360,360)
        } finally { decoder.release() }
    }
}
private fun export(ctx: Context, src: Source) {
    val resolver = ctx.contentResolver
    val movie = src.mime.startsWith("video/")
    val collection = if (movie) MediaStore.Video.Media.EXTERNAL_CONTENT_URI else MediaStore.Images.Media.EXTERNAL_CONTENT_URI
    val values = ContentValues().apply {
        put("_display_name","Galerie_" + System.currentTimeMillis() + "." + (android.webkit.MimeTypeMap.getSingleton().getExtensionFromMimeType(src.mime) ?: if (movie) "mp4" else "jpg"))
        put("mime_type",src.mime)
        put("is_pending",1)
    }
    val uri = requireNotNull(resolver.insert(collection,values))
    try {
        requireNotNull(resolver.openOutputStream(uri)).use { src.write(it) }
        check(resolver.update(uri,ContentValues().apply { put("is_pending",0) },null,null) == 1)
    } catch (e: Exception) { resolver.delete(uri,null,null); throw e }
}

private fun storeOne(ctx: Context, store: Locker, uri: Uri): ByteArray {
    require(uri.scheme == "content" && uri.authority != ctx.packageName + ".fileprovider")
    val resolver = ctx.contentResolver
    val mime = requireNotNull(resolver.getType(uri))
    require((mime.startsWith("video/") || mime.startsWith("image/")) && mime.length < 100)
    val id = java.util.UUID.randomUUID().toString()
    val tmp = File(store.root,"tmp-" + id)
    check(tmp.mkdir())
    try {
        val pub = store.publicKey()
        val key = BoxCrypto.generateDataKey()
        val body = File(tmp,"data")
        val info = requireNotNull(resolver.openInputStream(uri)).use { input ->
            body.outputStream().use { out ->
                BoxCrypto.encryptStream(input,out,key,mime).also { out.fd.sync() }
            }
        }
        check(info.totalEncryptedSize > 0)
        val wrapped = wrap(Cipher.ENCRYPT_MODE,pub,key.encoded + info.sha256 + mime.toByteArray())
        File(tmp,"key").persist(wrapped)
        check(File(tmp,"key").readBytes().contentEquals(wrapped))
        PrivateSeekableReader.open(body,key,info.sha256).use { check(it.plaintextBytes == info.totalEncryptedSize) }
        check(tmp.renameTo(File(store.root,"item-" + id)))
        return info.sha256
    } finally { if (tmp.exists()) tmp.deleteRecursively() }
}
private fun original(ctx: Context, uri: Uri, hash: ByteArray): Boolean {
    if (uri.authority != "media" || uri.query != null || uri.fragment != null ||
        !Regex("/[a-zA-Z0-9_-]+/(images/media|video/media|file)/[0-9]+").matches(uri.path.orEmpty())) return false
    val md = MessageDigest.getInstance("SHA-256")
    requireNotNull(ctx.contentResolver.openInputStream(uri)).use { stream ->
        val bytes = ByteArray(131072)
        while (true) {
            val n = stream.read(bytes)
            if (n < 0) break
            md.update(bytes,0,n)
        }
    }
    return MessageDigest.isEqual(md.digest(),hash)
}

class ImadDoor : ComponentActivity() {
    private var unlocked by mutableStateOf<PrivateKey?>(null)
    private var epoch by mutableIntStateOf(0)
    private var job: Job? = null
    override fun onPause() {
        epoch++
        unlocked = null
        job?.cancel()
        super.onPause()
    }
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        val store = Locker(this)
        setContent {
            MaterialTheme {
                Surface(Modifier.fillMaxSize()) {
                    val key = unlocked
                    if (key == null) androidx.compose.runtime.key(epoch) { Pin(store) } else Album(store,key)
                }
            }
        }
    }
    @Composable private fun Pin(store: Locker) {
        val prefs = remember { getSharedPreferences("lock-limit",0) }
        val fresh = remember { !store.config.exists() }
        var code by remember { mutableStateOf("") }
        var repeatCode by remember { mutableStateOf("") }
        var busy by remember { mutableStateOf(false) }
        var error by remember { mutableStateOf("") }
        Column(Modifier.systemBarsPadding().imePadding().verticalScroll(rememberScrollState()).padding(26.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Text(if (fresh) "Créer le code du coffre" else "Album privé",style = MaterialTheme.typography.headlineSmall)
            if (fresh) Text("Choisis un PIN indépendant de 6 à 12 chiffres. Sans ce code ou après désinstallation, les fichiers seront irrécupérables. Exporte tes fichiers importants avant de désinstaller.")
            OutlinedTextField(code,{ if (it.length <= 12 && it.all { c -> c in '0'..'9' }) code = it },
                label = { Text("Code PIN") }, singleLine = true, visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword))
            if (fresh) OutlinedTextField(repeatCode,{ repeatCode = it.take(12) },
                label = { Text("Confirmer le PIN") }, singleLine = true, visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword))
            if (error.isNotBlank()) Text(error)
            Button(enabled = !busy && code.length >= 6, onClick = {
                val wait = prefs.getLong("next",0) - System.currentTimeMillis()
                when {
                    wait > 0 -> error = "Réessaie dans " + (wait/1000+1) + " s."
                    fresh && code != repeatCode -> error = "Les deux codes diffèrent."
                    else -> {
                        val input = code
                        val attempt = epoch
                        busy = true
                        code = ""
                        repeatCode = ""
                        job = lifecycleScope.launch {
                            try {
                                val result = withContext(Dispatchers.IO) { store.open(input,fresh) }
                                if (attempt == epoch) {
                                    prefs.edit().clear().apply()
                                    unlocked = result
                                }
                            } catch (e: CancellationException) { throw e }
                            catch (_: Exception) {
                                val n = prefs.getInt("tries",0)+1
                                prefs.edit().putInt("tries",n).putLong("next",System.currentTimeMillis() +
                                    if (n < 5) 0L else 30000L * (1L shl minOf(n-5,6))).apply()
                                error = if (fresh) "Création impossible. Rouvre le coffre." else "PIN incorrect ou coffre inaccessible."
                            } finally { busy = false }
                        }
                    }
                }
            }) { Text(if (busy) "Vérification…" else if (fresh) "Créer" else "Ouvrir") }
            TextButton(onClick = { finish() }) { Text("Retour à la galerie") }
        }
    }
    @Composable private fun Album(store: Locker, secret: PrivateKey) {
        var entries by remember { mutableStateOf(store.entries()) }
        var selected by remember { mutableStateOf<File?>(null) }
        var erase by remember(selected) { mutableStateOf(false) }
        var deleting by remember { mutableStateOf(false) }
        val kinds = remember(secret) { mutableMapOf<File,Boolean>() }
        var exporting by remember { mutableStateOf(false) }
        val scope = rememberCoroutineScope()
        val current = selected
        BackHandler(enabled = current != null) { if (!deleting) selected = null }
        Column(Modifier.fillMaxSize().systemBarsPadding().padding(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                TextButton(enabled = !deleting, onClick = { if (current == null) finish() else selected = null }) { Text("Retour") }
                Text("Coffre · " + entries.size,modifier = Modifier.weight(1f))
                TextButton(onClick = { finish() }) { Text("Verrouiller") }
            }
            if (current == null) {
                if (getDatabasePath("lightforge-private.db").exists()) TextButton(onClick = {
                    setResult(Activity.RESULT_OK)
                    finish()
                }) { Text("Ancien album · verrouillage du téléphone") }
                Text("Pour ajouter des fichiers, utilise Partager → Galerie Imad – Importer.", modifier = Modifier.padding(8.dp))
                LazyVerticalGrid(columns = GridCells.Adaptive(105.dp), horizontalArrangement = Arrangement.spacedBy(3.dp),
                    verticalArrangement = Arrangement.spacedBy(3.dp)) {
                    items(entries,key = { it.name }) { entry ->
                        val preview by produceState<Pair<Bitmap?,Boolean>?>(null,entry) {
                            value = withContext(previewDispatcher) {
                                runCatching {
                                    val src = Source(entry,secret)
                                    thumbnail(src) to src.mime.startsWith("video/")
                                }.getOrNull()
                            }
                        }
                        Box(Modifier.aspectRatio(1f).background(androidx.compose.ui.graphics.Color.DarkGray)
                            .clickable { selected = entry },contentAlignment = Alignment.Center) {
                            val bmp = preview?.first
                            if (bmp != null) Image(bmp.asImageBitmap(),"Fichier privé",Modifier.fillMaxSize(),contentScale = ContentScale.Crop)
                            else Text("Ouvrir",color = androidx.compose.ui.graphics.Color.White)
                            if (preview?.second == true) Text("▶",color = androidx.compose.ui.graphics.Color.White)
                        }
                    }
                }
            } else {
                val src = remember(current) { runCatching { Source(current,secret) }.getOrNull() }
                if (src == null) Text("Impossible de lire ce fichier. Il reste dans le coffre.")
                else {
                    val movie = src.mime.startsWith("video/")
                    var previous by remember(current) { mutableStateOf<File?>(null) }
                    var following by remember(current) { mutableStateOf<File?>(null) }
                    var scanned by remember(current) { mutableStateOf(!movie) }
                    LaunchedEffect(current) {
                        if (movie) {
                            val index = entries.indexOf(current)
                            suspend fun findVideo(step: Int): File? {
                                var i = index + step
                                while (i in entries.indices) {
                                    ensureActive()
                                    val f = entries[i]
                                    val yes = kinds[f] ?: withContext(Dispatchers.IO) {
                                        runCatching { Source(f,secret).mime.startsWith("video/") }.getOrDefault(false)
                                    }.also { kinds[f] = it }
                                    if (yes) return f
                                    i += step
                                }
                                return null
                            }
                            following = findVideo(1)
                            previous = findVideo(-1)
                            scanned = true
                        }
                    }
                    Row(Modifier.fillMaxWidth(),horizontalArrangement = Arrangement.SpaceBetween) {
                        TextButton(enabled = !exporting && !deleting, onClick = {
                            exporting = true
                            scope.launch {
                                val ok = withContext(Dispatchers.IO) { runCatching { export(applicationContext,src) }.isSuccess }
                                exporting = false
                                Toast.makeText(this@ImadDoor, if (ok) "Copie visible dans la galerie" else "Export impossible",Toast.LENGTH_LONG).show()
                            }
                        }) { Text(if (exporting) "Export…" else "Exporter une copie") }
                        TextButton(enabled = !exporting && !deleting && scanned, onClick = { erase = true }) { Text("✕  Supprimer",color = MaterialTheme.colorScheme.error) }
                    }
                    if (erase) AlertDialog(onDismissRequest = { erase = false },
                        title = { Text("Supprimer définitivement du coffre ?") },
                        confirmButton = { TextButton(onClick = {
                            erase = false
                            deleting = true
                        }) { Text("Supprimer") } },
                        dismissButton = { TextButton(onClick = { erase = false }) { Text("Annuler") } })
                    if (deleting) {
                        CircularProgressIndicator()
                        LaunchedEffect(current, deleting) {
                            val after = following ?: previous
                            val ok = withContext(Dispatchers.IO) {
                                runCatching { current.deleteRecursively() }.getOrDefault(false)
                            }
                            if (ok) {
                                entries = store.entries()
                                selected = after?.takeIf { it in entries }
                            } else Toast.makeText(this@ImadDoor,"Suppression impossible",Toast.LENGTH_LONG).show()
                            deleting = false
                        }
                    } else if (movie) PrivateMovie(src,
                        previous?.let { f -> { selected = f } },
                        following?.let { f -> { selected = f } }, erase || exporting)
                    else {
                        val picture by produceState<Bitmap?>(null, current) {
                            value = withContext(Dispatchers.IO) { runCatching { image(src,3000) }.getOrNull() }
                        }
                        val bmp = picture
                        if (bmp == null) Text("Ouverture…") else Image(bmp.asImageBitmap(),"Photo",Modifier.fillMaxSize())
                    }
                }
            }
        }
    }
}

@Composable private fun ColumnScope.PrivateMovie(src: Source, previous: (() -> Unit)?, next: (() -> Unit)?, suspended: Boolean) {
    val blocked by rememberUpdatedState(suspended)
    var attempt by remember(src) { mutableIntStateOf(0) }
    key(src, attempt) {
        var ready by remember { mutableStateOf(false) }
        var error by remember { mutableStateOf<String?>(null) }
        var ratio by remember { mutableFloatStateOf(1f) }
        var target by remember { mutableStateOf<SurfaceHolder?>(null) }
        var playing by remember { mutableStateOf(false) }
        var player by remember { mutableStateOf<MediaPlayer?>(null) }
        var duration by remember { mutableIntStateOf(0) }
        var position by remember { mutableIntStateOf(0) }
        var dragging by remember { mutableStateOf(false) }
        fun time(ms: Int): String {
            val sec = ms.coerceAtLeast(0) / 1000
            return "%d:%02d".format(sec / 60, sec % 60)
        }
        fun seek(ms: Int) {
            if (!ready || blocked || duration <= 0) return
            position = ms.coerceIn(0, duration)
            runCatching { player?.seekTo(position.toLong(), MediaPlayer.SEEK_CLOSEST) }
                .onFailure { error = "Déplacement impossible" }
        }
        LaunchedEffect(ready, playing, blocked) {
            val p = player ?: return@LaunchedEffect
            if (ready && blocked && playing) {
                runCatching { p.pause() }
                playing = false
            }
            while (ready && playing && !blocked) {
                if (!dragging) position = runCatching { p.currentPosition }.getOrDefault(position).coerceIn(0, duration)
                delay(250)
            }
        }
        fun toggle() {
            val p = player ?: return
            if (blocked || !ready || error != null || target?.surface?.isValid != true) return
            try {
                if (p.isPlaying) { p.pause(); playing = false }
                else { if (duration > 0 && position >= duration) seek(0); p.start(); playing = true }
            } catch (_: Exception) { error = "Lecture interrompue" }
        }
        val message = error
        if (message != null) {
            Text(message)
            TextButton(onClick = { attempt++ }) { Text("Réessayer") }
        } else {
            Box(Modifier.weight(1f).fillMaxWidth().background(androidx.compose.ui.graphics.Color.Black),contentAlignment = Alignment.Center) {
            AndroidView(factory = { ctx ->
                SurfaceView(ctx).apply {
                    setSecure(true)
                    holder.addCallback(object : SurfaceHolder.Callback {
                        override fun surfaceCreated(h: SurfaceHolder) { target = h }
                        override fun surfaceChanged(h: SurfaceHolder, format: Int, w: Int, height: Int) {
                            if (h.surface.isValid) target = h
                        }
                        override fun surfaceDestroyed(h: SurfaceHolder) {
                            if (target === h) {
                                target = null
                                ready = false
                                playing = false
                                runCatching { player?.setDisplay(null) }
                            }
                        }
                    })
                    setOnClickListener { toggle() }
                }
            }, modifier = Modifier.aspectRatio(ratio))
            if (!ready) CircularProgressIndicator()
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(time(position),style = MaterialTheme.typography.labelMedium)
                Slider(value = position.toFloat(), onValueChange = { dragging = true; position = it.toInt() },
                    valueRange = 0f..duration.coerceAtLeast(1).toFloat(),
                    enabled = ready && duration > 0 && !blocked,
                    onValueChangeFinished = { seek(position); dragging = false },
                    modifier = Modifier.weight(1f).padding(horizontal = 8.dp))
                Text(time(duration),style = MaterialTheme.typography.labelMedium)
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
                TextButton(enabled = previous != null && !blocked,onClick = { previous?.invoke() },modifier = Modifier.semantics { contentDescription = "Vidéo précédente" }) { Text("◀") }
                TextButton(enabled = ready && !blocked,onClick = { seek(position - 10000) }) { Text("−10 s") }
                FilledTonalButton(enabled = ready && !blocked,onClick = { toggle() },contentPadding = PaddingValues(horizontal = 10.dp)) { Text(if (playing) "Pause" else "Lire") }
                TextButton(enabled = ready && !blocked,onClick = { seek(position + 10000) }) { Text("+10 s") }
                TextButton(enabled = next != null && !blocked,onClick = { next?.invoke() },modifier = Modifier.semantics { contentDescription = "Vidéo suivante" }) { Text("▶") }
            }
            val output = target
            if (output != null) LaunchedEffect(output) {
                var data: VideoBytes? = null
                var active: MediaPlayer? = null
                try {
                    withContext(Dispatchers.IO) { data = VideoBytes(src.reader()) }
                    if (target !== output || !output.surface.isValid) return@LaunchedEffect
                    val p = MediaPlayer()
                    active = p
                    player = p
                    p.setDisplay(output)
                    p.setOnErrorListener { mp, what, extra ->
                        if (player === mp && target === output) error = "Lecture impossible ($what / $extra)"
                        true
                    }
                    p.setOnPreparedListener { mp ->
                        if (player === mp && target === output && output.surface.isValid && error == null) {
                            if (mp.videoWidth > 0 && mp.videoHeight > 0) ratio = mp.videoWidth.toFloat()/mp.videoHeight
                            duration = mp.duration.coerceAtLeast(0)
                            ready = true
                            toggle()
                        }
                    }
                    p.setOnCompletionListener { if (player === it) { playing = false; position = duration } }
                    p.setDataSource(requireNotNull(data))
                    p.prepareAsync()
                    kotlinx.coroutines.awaitCancellation()
                } catch (e: CancellationException) { throw e }
                catch (_: Exception) { error = "Impossible d’ouvrir cette vidéo" }
                finally {
                    if (player === active) { player = null; ready = false; playing = false }
                    runCatching { active?.release() }
                    runCatching { data?.close() }
                }
            }
        }
    }
}

@Suppress("DEPRECATION")
class ImadReceive : ComponentActivity() {
    private var status by mutableStateOf("Préparation…")
    private var done by mutableStateOf(false)
    private var countdown by mutableIntStateOf(0)
    private var interrupted = false
    override fun onPause() {
        interrupted = true
        super.onPause()
    }
    private fun senderCanRead(uri: Uri): Boolean =
        if (Build.VERSION.SDK_INT >= 35) runCatching {
            initialCaller.checkContentUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) ==
                android.content.pm.PackageManager.PERMISSION_GRANTED
        }.getOrDefault(false)
        else intent.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION != 0 &&
            checkUriPermission(uri, android.os.Process.myPid(), android.os.Process.myUid(), Intent.FLAG_GRANT_READ_URI_PERMISSION) ==
                android.content.pm.PackageManager.PERMISSION_GRANTED
    private var removable = emptyList<Uri>()
    private var copied = 0
    private var total = 0
    private val request = registerForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) {
        finishReport(if (it.resultCode == Activity.RESULT_OK) removable.size else 0)
    }
    private fun finishReport(removed: Int) {
        status = "Importés : " + copied + " sur " + total + "\nOriginaux mis à la corbeille : " + removed +
            if (total > removed) "\nCertains originaux peuvent rester visibles. Vérifie la galerie." else ""
        done = true
    }
    private fun trash() {
        try {
            val pending = MediaStore.createTrashRequest(contentResolver,removable,true)
            request.launch(IntentSenderRequest.Builder(pending.intentSender).build())
        } catch (_: Exception) { finishReport(0) }
    }
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE or WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setContent {
            MaterialTheme {
                Surface(Modifier.fillMaxSize()) {
                    Column(Modifier.systemBarsPadding().padding(24.dp),verticalArrangement = Arrangement.Center) {
                        Text("Galerie Imad – Importer",style = MaterialTheme.typography.titleLarge)
                        Text(status,modifier = Modifier.padding(vertical = 18.dp))
                        if (countdown > 0) {
                            Button(onClick = { interrupted = true; countdown = 0; finishReport(0) }) {
                                Text("Annuler le retrait")
                            }
                        } else if (done) Button(onClick = { finish() }) { Text("Fermer") }
                        else LinearProgressIndicator()
                    }
                }
            }
        }
        if (state != null) {
            status = "Import interrompu ou terminé. Vérifie le coffre et les originaux avant de réessayer."
            done = true
            return
        }
        val store = Locker(this)
        if (!store.config.isFile) {
            status = "Configure d’abord l’import dans Galerie Imad par un appui long sur le logo. Aucun fichier déplacé."
            done = true
            return
        }
        val uris = runCatching {
            val list = when (intent.action) {
                Intent.ACTION_SEND -> listOfNotNull(intent.getParcelableExtra<Uri>(Intent.EXTRA_STREAM))
                Intent.ACTION_SEND_MULTIPLE -> intent.getParcelableArrayListExtra<Uri>(Intent.EXTRA_STREAM).orEmpty()
                else -> emptyList()
            }
            list.filterIsInstance<Uri>().distinct()
        }.getOrDefault(emptyList())
        total = uris.size
        if (total == 0) { status = "Aucun média reçu."; done = true; return }
        lifecycleScope.launch {
            val checked = linkedMapOf<Uri, ByteArray>()
            uris.forEachIndexed { index, uri ->
                status = "Chiffrement et vérification " + (index + 1) + " / " + total
                val result = withContext(Dispatchers.IO) {
                    runCatching {
                        require(senderCanRead(uri))
                        storeOne(applicationContext,store,uri)
                    }.getOrNull()
                }
                if (result != null) copied++
                if (result != null) checked[uri] = result
            }
            if (copied != total || interrupted) {
                finishReport(0)
                return@launch
            }
            status = "Vérification des originaux…"
            removable = withContext(Dispatchers.IO) {
                checked.mapNotNull { (uri, digest) ->
                    runCatching {
                        val target = if (uri.authority == "media") uri
                            else MediaStore.getMediaUri(applicationContext, uri) ?: return@runCatching null
                        target.takeIf { original(applicationContext, it, digest) }
                    }.getOrNull()
                }.distinct()
            }
            if (removable.isEmpty() || interrupted) {
                finishReport(0)
                return@launch
            }
            // Only initiate reversible removal while this share stays visible.
            if (Build.VERSION.SDK_INT >= 31 && MediaStore.canManageMedia(this@ImadReceive)) {
                for (seconds in 3 downTo 1) {
                    if (interrupted || !hasWindowFocus()) { interrupted = true; break }
                    countdown = seconds
                    status = "Coffre vérifié. Originaux vers la corbeille (" + removable.size + ") dans " + seconds + " s."
                    delay(1000L)
                    if (done) return@launch
                }
                countdown = 0
            }
            if (interrupted || !hasWindowFocus() || isFinishing) finishReport(0)
            else {
                status = "Retrait des originaux vérifiés…"
                trash()
            }
        }
    }
}
''',encoding='utf-8')

# PIN optionnel pour les nouveaux coffres, sans modifier les profils existants.
door=k/"ImadDoor.kt"
edit(door,'        var code by remember { mutableStateOf("") }','''        val options = remember { getSharedPreferences("imad-door-options",0) }
        var withoutPin by remember { mutableStateOf(!fresh && options.getBoolean("noPin",false)) }
        var code by remember { mutableStateOf("") }''')
edit(door,'Choisis un PIN indépendant de 6 à 12 chiffres. Sans ce code ou après désinstallation, les fichiers seront irrécupérables.', 'Choisis de 0 à 12 chiffres. En cas de PIN oublié ou de désinstallation, les fichiers seront irrécupérables.')
edit(door,'            OutlinedTextField(code,','''            if (fresh) Row(verticalAlignment = Alignment.CenterVertically) {
                Checkbox(checked = withoutPin, onCheckedChange = {
                    withoutPin = it
                    code = ""
                    repeatCode = ""
                    error = ""
                },enabled = !busy)
                Text("Sans PIN (0 chiffre)")
            }
            if (withoutPin) Text("Toute personne qui accède au téléphone déverrouillé peut ouvrir ce coffre.")
            if (!withoutPin) OutlinedTextField(code,''')
edit(door,'            if (fresh) OutlinedTextField(repeatCode,','            if (fresh && !withoutPin) OutlinedTextField(repeatCode,')
edit(door,'!busy && code.length >= 6','!busy && (withoutPin || code.length in 1..12)')
edit(door,'                        val input = code','                        val input = if (withoutPin) "imad-no-pin-v1" else code')
edit(door,'                                val result = withContext(Dispatchers.IO) { store.open(input,fresh) }','''                                val mode = withoutPin
                                val result = withContext(Dispatchers.IO) {
                                    synchronized(Locker::class.java) {
                                    if (fresh && !store.config.exists()) {
                                        check(options.edit().putBoolean("noPin",mode).commit())
                                    }
                                    store.open(input,fresh)
                                    }
                                }''')
edit(door,'else if (fresh) "Créer" else "Ouvrir"','else if (fresh && withoutPin) "Créer sans PIN" else if (fresh) "Créer" else "Ouvrir"')

edit(source("LibraryDao.kt"),'''@Dao
interface LibraryDao {''','''data class GalerieAnalysisCounts(val total: Long, val processed: Long, val labels: Long, val texts: Long)

@Dao
interface LibraryDao {
    @Query("""
SELECT COUNT(*) AS total,
COALESCE(SUM(CASE WHEN hasLabel = 1 AND hasText = 1 THEN 1 ELSE 0 END), 0) AS processed,
COALESCE(SUM(hasLabel), 0) AS labels,
COALESCE(SUM(hasText), 0) AS texts
FROM (
SELECT EXISTS (SELECT 1 FROM media_label_runs r WHERE r.volumeName=m.volumeName
    AND r.mediaStoreId=m.mediaStoreId AND r.generationModified=m.generationModified
    AND r.modelVersion=:labelVersion) AS hasLabel,
EXISTS (SELECT 1 FROM media_ocr o WHERE o.volumeName=m.volumeName
    AND o.mediaStoreId=m.mediaStoreId AND o.generationModified=m.generationModified
    AND o.modelVersion=:textVersion) AS hasText
FROM media_items m WHERE m.mediaType=1 AND m.isAccessible=1 AND m.isTrashed=0
) AS candidates
    """)
    suspend fun galerieAnalysisCounts(labelVersion: String, textVersion: String): GalerieAnalysisCounts
''')
edit(g,'    fun trashSearchHits(selected:', '''    suspend fun readGalleryCounts(): List<Long>? = withContext(Dispatchers.IO) {
        val active = runtime.value ?: return@withContext null
        val counts = active.database.libraryDao().galerieAnalysisCounts(
            ImageLabelMlEngine.ModelVersion, com.librestatic.lightforge.core.ml.OcrMlEngine.ModelVersion
        )
        listOf(counts.total, counts.processed, counts.labels, counts.texts)
    }

    fun trashSearchHits(selected:''')
edit(p,'                            onDeleteDetectedContent = viewModel::deleteAllLocalAnalysisData,','''                            onDeleteDetectedContent = viewModel::deleteAllLocalAnalysisData,
                            readGalleryCounts = viewModel::readGalleryCounts,''')
edit(s,'import androidx.compose.foundation.Image\n','''import androidx.compose.foundation.Image
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
''')
edit(s,'    onDeleteDetectedContent: () -> Unit,','''    onDeleteDetectedContent: () -> Unit,
    readGalleryCounts: suspend () -> List<Long>? = { null },''')
edit(s,'''            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(stringResource(R.string.search_analysis_body))''',r'''            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                val counts by produceState<List<Long>?>(null, detectedContentEnabled) {
                    while (true) {
                        value = try { readGalleryCounts() }
                            catch (cancel: kotlinx.coroutines.CancellationException) { throw cancel }
                            catch (_: Exception) { emptyList<Long>() }
                        kotlinx.coroutines.delay(4000L)
                    }
                }
                val data = counts
                Text("Analyse des photos", style = MaterialTheme.typography.titleMedium)
                when {
                    data == null -> Text("Calcul en cours…")
                    data.size != 4 -> Text("Progression indisponible. Nouvelle tentative automatique.")
                    data[0] == 0L -> Text("Aucune photo accessible pour le moment.")
                    else -> {
                        val total = data[0]
                        val completed = data[1]
                        val left = total - completed
                        val percent = completed * 100L / total
                        Text(percent.toString() + " % · " + completed + " / " + total, style = MaterialTheme.typography.titleLarge)
                        androidx.compose.material3.LinearProgressIndicator(
                            progress = { completed.toFloat() / total.toFloat() },
                            modifier = Modifier.fillMaxWidth(),
                        )
                        Text(when (left) {
                            0L -> "Toutes les photos détectées ont été analysées."
                            1L -> "1 photo restante"
                            else -> left.toString() + " photos restantes"
                        })
                        Text("Objets et tags · " + data[2] + " / " + total +
                            "\nLecture du texte · " + data[3] + " / " + total,
                            style = MaterialTheme.typography.bodyMedium)
                        Text("Une photo est comptée une seule fois après les deux analyses. Les visages sont traités séparément.",
                            style = MaterialTheme.typography.bodySmall)
                    }
                }
                if (!detectedContentEnabled) Text("Analyse désactivée. Appuie sur Activer pour reprendre.")
                Text(stringResource(R.string.search_analysis_body))''')


# Separate Android approval, verification and local refresh from the selection count.
edit(g,'    fun onSystemActionResult(requestId: Long, approved: Boolean) {','''    private val trashSync = MutableStateFlow<String?>(null)
    val trashSyncStatus = trashSync.asStateFlow()

    fun onSystemActionResult(requestId: Long, approved: Boolean) {''')
edit(g,'            val removedKeys = approvedTargets.mapTo(HashSet()) { it.key }','''            val deleting = approvedAction == MediaAction.Delete
            val syncing = approved && deleting
            if (deleting && !approved) galerieNotice("Suppression annulée ou refusée.")
            val start = coordinator.snapshot.value.progress
            if (syncing) trashSync.value = "Vérification de la suppression par Android…"
            val removedKeys = approvedTargets.mapTo(HashSet()) { it.key }
            try {''')
edit(g,'            if (approved) approvedTargets.forEach { runtime.value?.synchronizer?.applyRowHint(it.key) }','''            if (approved) {
                val sync = runtime.value?.synchronizer
                withContext(Dispatchers.IO) {
                    approvedTargets.forEachIndexed { index, target ->
                        if (syncing) trashSync.value = "Actualisation de la galerie · " +
                            (start.accounted + index + 1) + " / " + start.totalSelected
                        sync?.applyRowHint(target.key)
                    }
                }
            }''')
edit(g,'''                val completedProgress = snapshot.progress
                runtime.value?.activity?.let { activity ->''','''                val completedProgress = snapshot.progress
                if (syncing) {
                    val confirmed = completedProgress.completed
                    val unknown = completedProgress.totalSelected - confirmed
                    galerieNotice("Suppressions confirmées : " + confirmed +
                        if (unknown > 0) " · Non confirmées : " + unknown else "")
                }
                runtime.value?.activity?.let { activity ->''')
edit(g,'''                favoriteImportCursor = null
                savedStateHandle[FavoriteImportStateKey] = null
            }
        }
    }

    /** The grids an approved action''','''                favoriteImportCursor = null
                savedStateHandle[FavoriteImportStateKey] = null
            } else if (syncing && snapshot?.phase is com.librestatic.lightforge.core.mediastore.MediaActionPhase.RequestFailed) {
                galerieNotice("Suppression non confirmée. Vérifie la corbeille.")
            }
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                if (!syncing) throw failure
                releasePendingRemovals(pendingRemovalsFor(MediaAction.Delete), removedKeys)
                galerieNotice("Actualisation interrompue. Vérifie la corbeille avant toute nouvelle suppression.")
            } finally {
                if (syncing) trashSync.value = null
            }
        }
    }

    /** The grids an approved action''')
edit(p,'    val trashCount by viewModel.trashCount.collectAsState()','''    val trashCount by viewModel.trashCount.collectAsState()
    val trashSyncMessage by viewModel.trashSyncStatus.collectAsState()''')
edit(p,'                    visible = selectionCount > 0 && !(activeRoute == SurfaceRoute.DeviceFolders','                    visible = selectionCount > 0 && !(activeRoute == SurfaceRoute.Trash && trashSyncMessage != null) && !(activeRoute == SurfaceRoute.DeviceFolders')
edit(p,'                SurfaceRoute.Trash -> TrashContent(','''                SurfaceRoute.Trash -> if (trashSyncMessage != null) {
                    Box(Modifier.fillMaxSize(), contentAlignment = androidx.compose.ui.Alignment.Center) {
                        Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                            androidx.compose.material3.CircularProgressIndicator()
                            Text(trashSyncMessage.orEmpty(), modifier = Modifier.padding(16.dp))
                        }
                    }
                } else TrashContent(''')
edit(p,'if (trashCount > 0 && !trashSelectionMode && selectionCount == 0L)','if (trashSyncMessage == null && trashCount > 0 && !trashSelectionMode && selectionCount == 0L)')
trashScreen=source("TrashContent.kt")
edit(trashScreen,'''        thumbnailLoader == null || items.loadState.refresh is LoadState.Loading && items.itemCount == 0 -> {
            Box(modifier.fillMaxSize(), contentAlignment = Alignment.Center) { GalleryLoadingIndicator() }
        }''','''        thumbnailLoader == null || items.itemCount == 0 -> {
            val delayed = androidx.compose.runtime.produceState(false, items) {
                kotlinx.coroutines.delay(5000L)
                value = true
            }
            Box(modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                if (delayed.value || items.loadState.refresh is LoadState.Error) {
                    androidx.compose.foundation.layout.Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("La liste n’est pas encore disponible.")
                        androidx.compose.material3.TextButton(onClick = { items.refresh() }) { Text("Recharger la liste") }
                    }
                } else GalleryLoadingIndicator()
            }
        }''')


edit(p, 'onPauseDetectedContent = { viewModel.setAllLocalAnalysisEnabled(false) },','onPauseDetectedContent = { viewModel.setContentAnalysisEnabled(false) },')
edit(p, 'onEnablePeopleAnalysis = { viewModel.setPeopleAnalysisEnabled(true) },','''onEnablePeopleAnalysis = { viewModel.setPeopleAnalysisEnabled(true) },
                            onPausePeopleAnalysis = { viewModel.setPeopleAnalysisEnabled(false) },''')
edit(s, '    onEnablePeopleAnalysis: () -> Unit = {},','''    onEnablePeopleAnalysis: () -> Unit = {},
    onPausePeopleAnalysis: () -> Unit = {},''')
edit(s,'                Text("Analyse des photos", style = MaterialTheme.typography.titleMedium)','''                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("Regroupement des visages", modifier = Modifier.weight(1f), style = MaterialTheme.typography.titleMedium)
                    androidx.compose.material3.Switch(checked = peopleAnalysisEnabled, onCheckedChange = {
                        if (it) onEnablePeopleAnalysis() else onPausePeopleAnalysis()
                    })
                }
                Text("Regroupe les photos d’une même personne sur cet appareil.", style = MaterialTheme.typography.bodySmall)
                androidx.compose.material3.HorizontalDivider()
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("Tags et lecture du texte", modifier = Modifier.weight(1f), style = MaterialTheme.typography.titleMedium)
                    androidx.compose.material3.Switch(checked = detectedContentEnabled, onCheckedChange = {
                        if (it) onEnableDetectedContent() else onPauseDetectedContent()
                    })
                }
                if (!detectedContentEnabled) Text("Analyse des tags désactivée")
                Text("Progression des tags et du texte", style = MaterialTheme.typography.bodyMedium)''')
data=s.read_text(encoding="utf-8")
a=data.index('                if (!detectedContentEnabled) Text("Analyse désactivée.')
b=data.index('                if (detectedContentEnabled) {',a)
edit(s,data[a:b],'''                val rowColors = ListItemDefaults.colors(containerColor = Color.Transparent)
''')
edit(s,'''            TextButton(onClick = if (detectedContentEnabled) onPauseDetectedContent else onEnableDetectedContent) {
                Text(stringResource(if (detectedContentEnabled) R.string.search_analysis_pause else R.string.search_analysis_enable))
            }
        },
        dismissButton = {
            TextButton(onClick = { showDetectedContent = false })''','''            TextButton(onClick = { showDetectedContent = false })''')
edit(s, 'Text(stringResource(R.string.search_analysis_delete), color = MaterialTheme.colorScheme.error)','Text("Supprimer les données de toutes les analyses", color = MaterialTheme.colorScheme.error)')


collectionScreen=source("CollectionsContent.kt")
peopleScreen=source("PeopleContent.kt")
for screen, label in [(collectionScreen,"collections_people"),(peopleScreen,"people_title")]:
    content=screen.read_text(encoding="utf-8")
    token="stringResource(R.string."+label+")"
    assert token in content
    screen.write_text(content.replace(token,'"Regroupement"'),encoding="utf-8")
assert "onPersonClick(person.clusterId)" in peopleScreen.read_text(encoding="utf-8")

policyFile=source("MlWorkPolicy.kt")
workerFile=source("MlChunkWorker.kt")
schedFile=source("MlScheduler.kt")
with policyFile.open("a",encoding="utf-8") as out:
    out.write('''

internal fun MlTaskType.usesPhotoAnalysisPowerPolicy(): Boolean = when (this) {
    MlTaskType.ImageLabels, MlTaskType.Ocr, MlTaskType.FaceDetection,
    MlTaskType.FaceEmbeddings, MlTaskType.PersonClustering -> true
    else -> false
}
''')
edit(policyFile,'fun forMode(mode: MlRunMode): MlWorkPolicy {','fun forMode(mode: MlRunMode, task: MlTaskType? = null): MlWorkPolicy {')
edit(policyFile,'.setRequiresBatteryNotLow(true)', '.setRequiresBatteryNotLow(task?.usesPhotoAnalysisPowerPolicy() != true)')
data=workerFile.read_text(encoding="utf-8")
assert data.count("MlWorkPolicy.forMode(mode)")==2
workerFile.write_text(data.replace("MlWorkPolicy.forMode(mode)","MlWorkPolicy.forMode(mode, task)"),encoding="utf-8")
edit(workerFile,'                AndroidFullAnalysisEligibility(applicationContext),','''                if (task.usesPhotoAnalysisPowerPolicy()) FullAnalysisEligibility { true }
                else AndroidFullAnalysisEligibility(applicationContext),''')
edit(workerFile,'if (wait == MlBackoffWait.Charging) {','if (wait == MlBackoffWait.Charging && !task.usesPhotoAnalysisPowerPolicy()) {')
edit(schedFile,'MlTaskType.entries.filter { state.requestedMode(it) == MlRunMode.FullLibrary }','MlTaskType.entries.filter { !it.usesPhotoAnalysisPowerPolicy() && state.requestedMode(it) == MlRunMode.FullLibrary }')
edit(schedFile,'        state.waitReason(task)?.let { return it }','''        if (task.usesPhotoAnalysisPowerPolicy()) return state.waitReason(task)?.takeUnless { it == MlBackoffWait.Charging }
        state.waitReason(task)?.let { return it }''')
