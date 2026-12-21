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
