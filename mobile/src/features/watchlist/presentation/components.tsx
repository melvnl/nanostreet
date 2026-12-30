import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import type { AssetType } from '../business/models';
import { colors } from './theme';

export function Loading({ label }: { label: string }) {
  return (
    <View style={styles.centered}>
      <ActivityIndicator color={colors.accent} size="large" />
      <Text style={styles.secondary}>{label}</Text>
    </View>
  );
}

export function EmptyState({ title, hint }: { title: string; hint: string }) {
  return (
    <View style={styles.centered}>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.secondary}>{hint}</Text>
    </View>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <View style={styles.centered}>
      <View accessibilityRole="alert" style={[styles.notice, styles.errorNotice]}>
        <Text style={styles.title}>Could not load</Text>
        <Text style={styles.errorText}>{message}</Text>
      </View>
      <Button label="Try again" onPress={onRetry} />
    </View>
  );
}

export function ErrorNotice({ title, message }: { title?: string; message: string }) {
  return (
    <View accessibilityRole="alert" style={[styles.notice, styles.errorNotice]}>
      {title && <Text style={styles.errorTitle}>{title}</Text>}
      <Text style={styles.errorText}>{message}</Text>
    </View>
  );
}

export function WarningNotice({ title, lines }: { title: string; lines: string[] }) {
  return (
    <View accessibilityRole="alert" style={[styles.notice, styles.warningNotice]}>
      <Text style={styles.warningTitle}>{title}</Text>
      {lines.map((line) => (
        <Text key={line} style={styles.warningText}>
          {line}
        </Text>
      ))}
    </View>
  );
}

export type ActionFailure = { title: string; message: string };

/** Sits above the scrolling list, so a failure is seen however far the user has scrolled. */
export function PinnedFailure({ failure }: { failure: ActionFailure | null }) {
  return (
    failure && (
      <View style={styles.pinned}>
        <ErrorNotice message={failure.message} title={failure.title} />
      </View>
    )
  );
}

type ButtonProps = {
  label: string;
  onPress: () => void;
  kind?: 'primary' | 'secondary';
  disabled?: boolean;
  accessibilityLabel?: string;
};

export function Button({
  label,
  onPress,
  kind = 'primary',
  disabled = false,
  accessibilityLabel = label,
}: ButtonProps) {
  return (
    <Pressable
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        kind === 'primary' ? styles.primaryButton : styles.secondaryButton,
        (pressed || disabled) && styles.faded,
      ]}
    >
      <Text style={kind === 'primary' ? styles.primaryLabel : styles.secondaryLabel}>{label}</Text>
    </Pressable>
  );
}

type SwitchProps<T extends string> = {
  options: { value: T; label: string }[];
  selected: T;
  onSelect: (value: T) => void;
};

export function PillSwitch<T extends string>({ options, selected, onSelect }: SwitchProps<T>) {
  return (
    <View style={styles.switch}>
      {options.map(({ value, label }) => (
        <Pressable
          accessibilityRole="button"
          accessibilityState={{ selected: value === selected }}
          key={value}
          onPress={() => onSelect(value)}
          style={[styles.switchOption, value === selected && styles.switchSelected]}
        >
          <Text style={value === selected ? styles.primaryLabel : styles.secondary}>{label}</Text>
        </Pressable>
      ))}
    </View>
  );
}

export function AssetTypeBadge({ type }: { type: AssetType }) {
  return (
    <View style={styles.badge}>
      <Text style={styles.badgeText}>{type === 'stock' ? 'Stock' : 'Crypto'}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  centered: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 14, padding: 24 },
  title: { color: colors.text, fontSize: 20, fontWeight: '600', textAlign: 'center' },
  secondary: { color: colors.secondaryText, fontSize: 15, textAlign: 'center' },
  notice: { alignSelf: 'stretch', borderRadius: 16, borderWidth: 1, gap: 4, padding: 14 },
  pinned: { paddingHorizontal: 16, paddingTop: 12 },
  errorNotice: { backgroundColor: colors.errorBackground, borderColor: colors.error },
  errorTitle: { color: colors.error, fontSize: 15, fontWeight: '600' },
  errorText: { color: colors.error, fontSize: 15 },
  warningNotice: { backgroundColor: colors.warningBackground, borderColor: colors.warning },
  warningTitle: { color: colors.warning, fontSize: 15, fontWeight: '600' },
  warningText: { color: colors.warning, fontSize: 14 },
  button: {
    alignItems: 'center',
    borderRadius: 24,
    justifyContent: 'center',
    minHeight: 44,
    paddingHorizontal: 18,
  },
  primaryButton: { backgroundColor: colors.accent },
  secondaryButton: { backgroundColor: colors.control, borderColor: colors.border, borderWidth: 1 },
  primaryLabel: { color: colors.onAccent, fontSize: 15, fontWeight: '600' },
  secondaryLabel: { color: colors.text, fontSize: 15 },
  faded: { opacity: 0.5 },
  switch: {
    backgroundColor: colors.control,
    borderColor: colors.border,
    borderRadius: 24,
    borderWidth: 1,
    flexDirection: 'row',
    padding: 3,
  },
  switchOption: {
    alignItems: 'center',
    borderRadius: 20,
    flex: 1,
    justifyContent: 'center',
    minHeight: 40,
  },
  switchSelected: { backgroundColor: colors.text },
  badge: {
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    paddingHorizontal: 7,
    paddingVertical: 2,
  },
  badgeText: { color: colors.secondaryText, fontSize: 12 },
});
