import type { ReactNode } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import type { WatchlistItem } from '../business/models';
import { AssetTypeBadge } from './components';
import {
  formatChange,
  formatComparedWith,
  formatPrice,
  formatQuotedInCents,
  formatTime,
} from './format';
import { colors } from './theme';

export function ItemRow({ item, actions }: { item: WatchlistItem; actions: ReactNode }) {
  const quotedInCents = item.price === null ? null : formatQuotedInCents(item.price, item.currency);

  return (
    <View style={styles.card}>
      <View style={styles.row}>
        <View style={styles.identity}>
          <View style={styles.symbolLine}>
            <Text style={styles.symbol}>{item.symbol}</Text>
            <AssetTypeBadge type={item.assetType} />
          </View>
          <Text numberOfLines={2} style={styles.secondary}>
            {item.name}
          </Text>
        </View>
        <View style={styles.quote}>
          {item.price === null ? (
            <Text style={styles.missing}>No price</Text>
          ) : (
            <Text adjustsFontSizeToFit numberOfLines={1} style={styles.price}>
              {formatPrice(item.price, item.currency)}
            </Text>
          )}
          {quotedInCents && <Text style={styles.small}>{quotedInCents}</Text>}
          {item.changePercent === null ? (
            <Text style={styles.missing}>No daily change</Text>
          ) : (
            <Text style={[styles.change, { color: changeColor(item.changePercent) }]}>
              {formatChange(item.changePercent)}
            </Text>
          )}
          {item.comparedWith && (
            <Text style={styles.small}>{formatComparedWith(item.comparedWith)}</Text>
          )}
        </View>
      </View>
      {item.problem && <Text style={styles.problem}>{item.problem}</Text>}
      <View style={styles.footer}>
        <Text style={styles.small}>
          {item.pricedAt && `Price from ${formatTime(item.pricedAt)}`}
        </Text>
        <View style={styles.actions}>{actions}</View>
      </View>
    </View>
  );
}

function changeColor(percent: number): string {
  if (percent === 0) {
    return colors.text;
  }
  return percent > 0 ? colors.gain : colors.loss;
}

const styles = StyleSheet.create({
  card: { backgroundColor: colors.card, borderRadius: 18, gap: 10, padding: 16 },
  row: { flexDirection: 'row', gap: 12, justifyContent: 'space-between' },
  identity: { flex: 1, gap: 4 },
  symbolLine: { alignItems: 'center', flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  symbol: { color: colors.text, fontSize: 18, fontWeight: '600' },
  secondary: { color: colors.secondaryText, fontSize: 14 },
  quote: { alignItems: 'flex-end', flex: 1, gap: 2 },
  price: { color: colors.text, fontSize: 18, fontVariant: ['tabular-nums'] },
  change: { fontSize: 16, fontVariant: ['tabular-nums'], fontWeight: '600' },
  missing: { color: colors.warning, fontSize: 15, fontStyle: 'italic' },
  problem: { color: colors.warning, fontSize: 14 },
  small: { color: colors.secondaryText, fontSize: 12 },
  footer: { alignItems: 'center', flexDirection: 'row', justifyContent: 'space-between' },
  actions: { flexDirection: 'row', gap: 8 },
});
