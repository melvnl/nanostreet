import { useEffect, useState } from 'react';
import { FlatList, StyleSheet, Text, TextInput, View } from 'react-native';

import { HttpError } from '../../../infrastructure/http/client';
import type { FoundAsset, SearchOutcome } from '../business/models';
import { assetKey } from '../business/watchlist';
import { addItem, searchAssets } from '../service/watchlistApi';
import {
  AssetTypeBadge,
  Button,
  EmptyState,
  ErrorNotice,
  ErrorState,
  Loading,
  WarningNotice,
} from './components';
import { colors } from './theme';
import { messageOf } from './useLoad';

/** Waits for a pause in typing, so each letter does not cost a request to both providers. */
const TYPING_PAUSE_MS = 400;

type SearchState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'failed'; message: string }
  | { status: 'loaded'; outcome: SearchOutcome };

type Props = {
  watchlistId: number;
  /** Keys of the assets that were in the watchlist when this screen opened. */
  savedAssetKeys: string[];
};

export function AddAssetScreen({ watchlistId, savedAssetKeys }: Props) {
  const [query, setQuery] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [search, setSearch] = useState<SearchState>({ status: 'idle' });
  const [addStates, setAddStates] = useState<Record<string, 'adding' | 'added'>>({});
  const [addError, setAddError] = useState<string | null>(null);

  const searchText = query.trim();
  useEffect(() => {
    if (searchText === '') {
      return;
    }
    let outdated = false;
    const timer = setTimeout(async () => {
      try {
        const outcome = await searchAssets(searchText);
        if (!outdated) {
          setSearch({ status: 'loaded', outcome });
        }
      } catch (error) {
        if (!outdated) {
          setSearch({ status: 'failed', message: messageOf(error) });
        }
      }
    }, TYPING_PAUSE_MS);
    return () => {
      outdated = true;
      clearTimeout(timer);
    };
  }, [searchText, attempt]);

  const changeQuery = (text: string) => {
    setQuery(text);
    if (text.trim() !== searchText) {
      setSearch({ status: text.trim() === '' ? 'idle' : 'loading' });
    }
  };

  const retry = () => {
    setSearch({ status: 'loading' });
    setAttempt(attempt + 1);
  };

  const add = async (asset: FoundAsset) => {
    const key = assetKey(asset);
    setAddError(null);
    setAddStates((states) => ({ ...states, [key]: 'adding' }));
    try {
      await addItem(watchlistId, asset);
      setAddStates((states) => ({ ...states, [key]: 'added' }));
    } catch (error) {
      setAddError(messageOf(error));
      const alreadySaved = error instanceof HttpError && error.code === 'duplicate_asset';
      setAddStates(({ [key]: _, ...others }) =>
        alreadySaved ? { ...others, [key]: 'added' } : others,
      );
    }
  };

  return (
    <View style={styles.screen}>
      <TextInput
        accessibilityLabel="Search stocks and crypto"
        autoCapitalize="none"
        autoCorrect={false}
        autoFocus
        maxLength={100}
        onChangeText={changeQuery}
        placeholder="Symbol or name, like BRK.B or bitcoin"
        placeholderTextColor={colors.secondaryText}
        style={styles.input}
        value={query}
      />
      {addError && <ErrorNotice message={addError} />}
      {search.status === 'idle' && (
        <EmptyState title="Find an asset" hint="Search stocks and crypto by symbol or name." />
      )}
      {search.status === 'loading' && <Loading label="Searching…" />}
      {search.status === 'failed' && <ErrorState message={search.message} onRetry={retry} />}
      {search.status === 'loaded' && (
        <FlatList
          contentContainerStyle={styles.list}
          data={search.outcome.results}
          keyExtractor={assetKey}
          keyboardShouldPersistTaps="handled"
          ListHeaderComponent={
            search.outcome.failures.length > 0 ? (
              <View style={styles.header}>
                <WarningNotice
                  lines={search.outcome.failures}
                  title="This search is incomplete"
                />
                <Button kind="secondary" label="Search again" onPress={retry} />
              </View>
            ) : undefined
          }
          ListEmptyComponent={
            search.outcome.failures.length > 0 ? undefined : (
              <EmptyState title="No matches" hint={`Nothing found for “${searchText}”.`} />
            )
          }
          renderItem={({ item }) => {
            const key = assetKey(item);
            const addState = addStates[key] ?? (savedAssetKeys.includes(key) ? 'added' : undefined);
            return (
              <View style={styles.card}>
                <View style={styles.identity}>
                  <View style={styles.symbolLine}>
                    <Text style={styles.symbol}>{item.symbol}</Text>
                    <AssetTypeBadge type={item.assetType} />
                  </View>
                  <Text style={styles.name}>{item.name}</Text>
                  <Text style={styles.distinction}>{distinctionOf(item)}</Text>
                </View>
                <Button
                  accessibilityLabel={`Add ${item.name}`}
                  disabled={addState !== undefined}
                  label={addState === 'added' ? 'Added' : addState === 'adding' ? 'Adding…' : 'Add'}
                  onPress={() => add(item)}
                />
              </View>
            );
          }}
        />
      )}
    </View>
  );
}

/** Tells apart assets with the same symbol: five coins are called PEPE. */
function distinctionOf(asset: FoundAsset): string {
  if (asset.assetType === 'stock') {
    return asset.exchange ?? 'Unknown exchange';
  }
  const rank = asset.marketCapRank === null ? 'unranked' : `rank #${asset.marketCapRank}`;
  return `${asset.providerId} · ${rank}`;
}

const styles = StyleSheet.create({
  screen: { flex: 1, gap: 12, padding: 16 },
  input: {
    backgroundColor: colors.control,
    borderColor: colors.border,
    borderRadius: 24,
    borderWidth: 1,
    color: colors.text,
    fontSize: 16,
    minHeight: 48,
    paddingHorizontal: 16,
  },
  list: { flexGrow: 1, gap: 12, paddingBottom: 32 },
  header: { gap: 10 },
  card: {
    alignItems: 'center',
    backgroundColor: colors.card,
    borderRadius: 18,
    flexDirection: 'row',
    gap: 12,
    padding: 16,
  },
  identity: { flex: 1, gap: 4 },
  symbolLine: { alignItems: 'center', flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  symbol: { color: colors.text, fontSize: 18, fontWeight: '600' },
  name: { color: colors.text, fontSize: 14 },
  distinction: { color: colors.secondaryText, fontSize: 13 },
});
