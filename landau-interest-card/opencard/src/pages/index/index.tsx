import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Image, Text, View } from "@tarojs/components";
import Taro, {
  useCardTaro,
  useDidHide,
  useDidShow,
  useLoad,
  useReady,
  useUnload,
} from "@tarojs/taro";
import { navigateToMiniProgram } from "@open-dy/vibecoding-sdk-opencard/interest-card/runtime/opencard";
import {
  extractOpenCardLoadData,
  resolveCardData,
  type CardData,
  type OpenCardLoadData,
} from "@/services/card-data";
import {
  describeWave,
  PHASE_OPTIONS,
  RATIO_OPTIONS,
  ratioLabel,
  type Phase,
  type Ratio,
  type WaveKey,
} from "../../../card-data/wave-model";
import "./index.css";

const miniAppPreloadAppList = [APP_ID].filter((id) => id.length > 0);

type SelectorQueryLike = {
  select(selector: string): {
    boundingClientRect(): {
      exec(callback: (result: unknown[]) => void): void;
    };
  };
};

function useActualTti(ready: boolean) {
  const pageRef = useRef(Taro.getCurrentInstance().page);
  const sentRef = useRef(false);
  const [shown, setShown] = useState(false);

  useDidShow(() => setShown(true));
  useDidHide(() => setShown(false));
  useUnload(() => {
    pageRef.current = null;
  });

  useEffect(() => {
    const page = pageRef.current;
    if (!shown || !ready || sentRef.current || typeof page?.setData !== "function") return;
    try {
      page.setData({ __lynx_timing_actual_tti: { stage: "content_ready" } });
      sentRef.current = true;
    } catch {
      // 观测能力异常不能阻断实验操作。
    }
  }, [shown, ready]);
}

export default function IndexPage() {
  const taroRef = useRef<openCardTaro>();
  const mountedRef = useRef(true);
  const bootstrappedRef = useRef(false);
  const loadDataRef = useRef<OpenCardLoadData>();
  const miniAppReadyRef = useRef(false);
  const miniAppShownRef = useRef(false);
  const miniAppPreloadAttemptedRef = useRef(false);
  const [cardData, setCardData] = useState<CardData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [phase, setPhase] = useState<Phase>(0);
  const [ratio, setRatio] = useState<Ratio>(1);
  const [compact, setCompact] = useState(true);
  const [hasValidSize, setHasValidSize] = useState(false);
  const [waveFailed, setWaveFailed] = useState(false);
  const [waveSettled, setWaveSettled] = useState(false);
  const [navigationFailed, setNavigationFailed] = useState(false);

  useEffect(() => {
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const measureWidget = useCallback(() => {
    const taro = taroRef.current;
    if (!taro || !mountedRef.current) return;
    try {
      const query = taro.createSelectorQuery() as unknown as SelectorQueryLike;
      query.select(".widget-root").boundingClientRect().exec((result) => {
        if (!mountedRef.current) return;
        const rect = result[0] as { width?: unknown; height?: unknown } | null;
        const width = typeof rect?.width === "number" ? rect.width : 0;
        const height = typeof rect?.height === "number" ? rect.height : 0;
        if (width > 0 && height > 0) {
          setHasValidSize(true);
          setCompact(height < 360);
        }
      });
    } catch (error) {
      console.error("[wave] failed to measure widget", error);
    }
  }, []);

  const tryPreloadMiniApps = useCallback(() => {
    if (
      miniAppPreloadAttemptedRef.current ||
      !miniAppReadyRef.current ||
      !miniAppShownRef.current
    ) return;
    const taro = taroRef.current;
    if (!taro) return;
    miniAppPreloadAttemptedRef.current = true;
    if (miniAppPreloadAppList.length === 0 || typeof taro.preloadMiniApp !== "function") return;
    try {
      void Promise.resolve(
        taro.preloadMiniApp({ appList: miniAppPreloadAppList }),
      ).catch(() => undefined);
    } catch {
      // 预加载失败不影响用户主动进入落地页。
    }
  }, []);

  const bootstrapCardData = useCallback(async () => {
    const taro = taroRef.current;
    if (!taro) return;
    try {
      const data = await resolveCardData(taro, loadDataRef.current);
      if (mountedRef.current) setCardData(data ?? null);
    } catch (error) {
      console.error("[wave] failed to resolve packaged experiment", error);
      if (mountedRef.current) setCardData(null);
    } finally {
      if (mountedRef.current) setIsLoading(false);
    }
  }, []);

  const tryBootstrapCardData = useCallback(() => {
    if (bootstrappedRef.current || !taroRef.current) return;
    bootstrappedRef.current = true;
    void bootstrapCardData();
  }, [bootstrapCardData]);

  useLoad((...args: unknown[]) => {
    const query = args[0] as Record<string, unknown> | undefined;
    const data = args[1] as OpenCardLoadData | undefined;
    loadDataRef.current = extractOpenCardLoadData(query, data);
    tryBootstrapCardData();
  });

  useCardTaro((taro) => {
    taroRef.current = taro;
    tryBootstrapCardData();
    tryPreloadMiniApps();
  });

  useReady(() => {
    miniAppReadyRef.current = true;
    tryPreloadMiniApps();
    measureWidget();
  });

  useDidShow(() => {
    miniAppShownRef.current = true;
    tryPreloadMiniApps();
    measureWidget();
  });

  const experiment = cardData?.experiment;
  const result = describeWave(phase, ratio);
  const waveKey = `${phase}-${ratio}` as WaveKey;
  const waveUrl = experiment?.waves[waveKey] ?? "";
  const currentCondition = `相位差 ${phase}° · 第二列 ${ratioLabel(ratio)}`;
  const inputReady = Boolean(experiment && hasValidSize);
  useActualTti(inputReady && waveSettled);

  const selectPhase = (nextPhase: Phase) => {
    if (!experiment || nextPhase === phase) return;
    setPhase(nextPhase);
    setWaveFailed(false);
    setWaveSettled(false);
  };

  const selectRatio = (nextRatio: Ratio) => {
    if (!experiment || nextRatio === ratio) return;
    setRatio(nextRatio);
    setWaveFailed(false);
    setWaveSettled(false);
  };

  const openLaboratory = async () => {
    const taro = taroRef.current;
    if (!taro || !experiment) {
      setNavigationFailed(true);
      return;
    }
    setNavigationFailed(false);
    try {
      const navigationResult = await navigateToMiniProgram(taro, {
        path: `pages/index/index?phase=${phase}&ratio=${ratio}`,
      });
      console.log("[wave] navigateToMiniProgram success", navigationResult);
    } catch (error) {
      console.error("[wave] navigateToMiniProgram fail", error);
      if (mountedRef.current) setNavigationFailed(true);
    }
  };

  const waveVisual = waveFailed ? (
    <View className="wave-fallback">
      <Text className="wave-fallback-text">波形图暂未载入</Text>
      <Text className="wave-fallback-note">读数仍由同一模型计算</Text>
    </View>
  ) : (
    <Image
      className="wave-image"
      src={waveUrl}
      mode="aspectFit"
      ariaLabel={`${currentCondition}的输入波与合成波图`}
      onLoad={() => setWaveSettled(true)}
      onError={() => {
        setWaveFailed(true);
        setWaveSettled(true);
        console.error("[wave] image failed", { phase, ratio });
      }}
    />
  );

  return (
    <View className={`widget-root ${compact ? "widget-compact" : "widget-regular"}`}>
      <View
        className={`widget-body ${compact ? "is-compact" : "is-regular"}`}
        __lynx_timing_flag="__lynx_timing_actual_fmp"
      >
        {isLoading ? (
          <View className="widget-state">
            <Text className="widget-state-message">正在校准波形…</Text>
          </View>
        ) : !experiment ? (
          <View className="widget-state">
            <Text className="widget-state-message">实验内容暂不可用</Text>
          </View>
        ) : (
          <>
            <View className="experiment-heading">
              <Text className="experiment-kicker">{`${experiment.title} · ${experiment.subtitle}`}</Text>
              <Text className="experiment-condition">{currentCondition}</Text>
            </View>

            {compact ? (
              <View className="compact-lab">
                <View className="compact-wave">{waveVisual}</View>
                <View className="compact-reading">
                  <Text className="reading-label">合成振幅</Text>
                  <Text className="compact-value">{result.amplitudeText}</Text>
                  <Text className="compact-conclusion">{result.conclusion}</Text>
                </View>
              </View>
            ) : (
              <>
                <View className="regular-wave-frame">{waveVisual}</View>
                <View className="wave-legend">
                  <View className="legend-item">
                    <View className="legend-line legend-input-one" />
                    <Text className="legend-text">第一列 y1</Text>
                  </View>
                  <View className="legend-item">
                    <View className="legend-line legend-input-two" />
                    <Text className="legend-text">第二列 y2</Text>
                  </View>
                  <View className="legend-item">
                    <View className="legend-line legend-result" />
                    <Text className="legend-text">合成波</Text>
                  </View>
                </View>
                <View className="regular-result">
                  <View className="reading-row">
                    <Text className="reading-label">合成振幅 |Y|</Text>
                    <Text className="regular-value">{result.amplitudeText}</Text>
                  </View>
                  <Text className="wave-formula">|Y| = A√(1 + r² + 2r cosφ)</Text>
                  <Text className="regular-explanation">{result.conclusion}</Text>
                </View>
              </>
            )}

            <View className="control-stack">
              <View className="control-group">
                <Text className="control-label">相位差</Text>
                <View className="option-row">
                  {PHASE_OPTIONS.map((option) => (
                    <Button
                      key={option}
                      hideBorder
                      className={`experiment-option ${phase === option ? "is-selected" : ""}`}
                      ariaLabel={`将相位差设为 ${option}°`}
                      onClick={() => selectPhase(option)}
                    >
                      <Text className="experiment-option-text">{`${option}°`}</Text>
                    </Button>
                  ))}
                </View>
              </View>
              <View className="control-group">
                <Text className="control-label">第二列</Text>
                <View className="option-row">
                  {RATIO_OPTIONS.map((option) => (
                    <Button
                      key={option}
                      hideBorder
                      className={`experiment-option ${ratio === option ? "is-selected" : ""}`}
                      ariaLabel={`将第二列振幅设为 ${ratioLabel(option)}`}
                      onClick={() => selectRatio(option)}
                    >
                      <Text className="experiment-option-text">{ratioLabel(option)}</Text>
                    </Button>
                  ))}
                </View>
              </View>
            </View>
          </>
        )}
      </View>

      <View className="widget-footer">
        {navigationFailed ? (
          <Text className="navigation-error">暂时无法打开实验室，请再试一次</Text>
        ) : null}
        <Button
          hideBorder
          className="widget-primary-cta"
          disabled={!experiment}
          ariaLabel="带着当前读数进入实验室"
          onClick={() => void openLaboratory()}
        >
          <Text className="widget-primary-cta-text">带着当前读数进入实验室</Text>
          <Text className="widget-primary-cta-arrow">↗</Text>
        </Button>
      </View>
    </View>
  );
}
