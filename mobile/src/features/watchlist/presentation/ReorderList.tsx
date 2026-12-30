import { Pressable, StyleSheet, Text, View } from 'react-native';
import ReorderableList, { useReorderableDrag } from 'react-native-reorderable-list';

import type { WatchlistItem } from '../business/models';
import { AssetTypeBadge, Button } from './components';
import { colors } from './theme';

const HOLD_TO_DRAG_MS = 200;

type Props = {
  items: WatchlistItem[];
  saving: boolean;
  onMove: (from: number, to: number) => void;
  onSave: () => void;
  onCancel: () => void;
};

export function ReorderList({ items, saving, onMove, onSave, onCancel }: Props) {
  return (
    <View style={styles.screen}>
      <View style={styles.header}>
        <View style={styles.buttons}>
          <Button disabled={saving} label="Save order" onPress={onSave} />
          <Button disabled={saving} kind="secondary" label="Cancel" onPress={onCancel} />
        </View>
        <Text style={styles.hint}>Hold a row, then drag it.</Text>
      </View>
      <ReorderableList
        accessibilityLabel="Items to reorder"
        contentContainerStyle={styles.list}
        data={items}
        dragEnabled={!saving}
        keyExtractor={(item) => String(item.id)}
        onReorder={({ from, to }) => onMove(from, to)}
        // Just after the hold, so scrolling and swiping back still work.
        panActivateAfterLongPress={HOLD_TO_DRAG_MS + 20}
        renderItem={({ item, index }) => (
          <ReorderRow
            index={index}
            item={item}
            itemCount={items.length}
            onMove={(to) => !saving && onMove(index, to)}
          />
        )}
        style={styles.screen}
      />
    </View>
  );
}

type RowProps = {
  item: WatchlistItem;
  index: number;
  itemCount: number;
  onMove: (to: number) => void;
};

function ReorderRow({ item, index, itemCount, onMove }: RowProps) {
  const drag = useReorderableDrag();
  // Dragging does not work with a screen reader, which offers these actions instead.
  const moves = [
    { name: 'moveUp', label: 'Move up', to: index - 1 },
    { name: 'moveDown', label: 'Move down', to: index + 1 },
    { name: 'moveToTop', label: 'Move to top', to: 0 },
  ].filter(({ to }) => to !== index && to >= 0 && to < itemCount);

  return (
    <Pressable
      accessibilityActions={moves.map(({ name, label }) => ({ name, label }))}
      accessibilityLabel={`${item.symbol}, ${item.name}, position ${index + 1} of ${itemCount}`}
      delayLongPress={HOLD_TO_DRAG_MS}
      onAccessibilityAction={({ nativeEvent }) => {
        const move = moves.find(({ name }) => name === nativeEvent.actionName);
        if (move) {
          onMove(move.to);
        }
      }}
      onLongPress={drag}
      style={styles.row}
    >
      <View style={styles.identity}>
        <View style={styles.symbolLine}>
          <Text style={styles.symbol}>{item.symbol}</Text>
          <AssetTypeBadge type={item.assetType} />
        </View>
        <Text numberOfLines={1} style={styles.name}>
          {item.name}
        </Text>
      </View>
      <Text style={styles.handle}>≡</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  header: { gap: 10, padding: 16, paddingBottom: 8 },
  buttons: { flexDirection: 'row', gap: 10 },
  hint: { color: colors.secondaryText, fontSize: 14 },
  list: { paddingBottom: 32, paddingHorizontal: 16 },
  row: {
    alignItems: 'center',
    backgroundColor: colors.card,
    borderRadius: 16,
    flexDirection: 'row',
    gap: 12,
    marginVertical: 4,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  identity: { flex: 1, gap: 2 },
  symbolLine: { alignItems: 'center', flexDirection: 'row', gap: 8 },
  symbol: { color: colors.text, fontSize: 17, fontWeight: '600' },
  name: { color: colors.secondaryText, fontSize: 13 },
  handle: { color: colors.secondaryText, fontSize: 26 },
});
