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
