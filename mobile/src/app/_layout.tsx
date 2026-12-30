import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { GestureHandlerRootView } from 'react-native-gesture-handler';

import { colors } from '../features/watchlist/presentation/theme';

export default function RootLayout() {
  return (
    <GestureHandlerRootView>
      <StatusBar style="light" />
      <Stack
        screenOptions={{
          contentStyle: { backgroundColor: colors.background },
          headerShadowVisible: false,
          headerStyle: { backgroundColor: colors.background },
          headerTintColor: colors.text,
        }}
      >
        <Stack.Screen name="index" options={{ title: 'Watchlists' }} />
        <Stack.Screen name="watchlist/[id]/index" options={{ title: '' }} />
        <Stack.Screen name="watchlist/[id]/add" options={{ title: 'Add asset' }} />
      </Stack>
    </GestureHandlerRootView>
  );
}
