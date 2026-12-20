import { useCallback, useEffect, useRef, useState } from 'react'
import { Image, Text, View } from '@tarojs/components'
import Taro, { useDidHide, useDidShow, useLoad, useUnload } from '@tarojs/taro'
import { Button } from '@open-dy/vibecoding-sdk-taro/ui/button'
import { CustomNavSpace } from '@/components/custom-nav-space'
import {
  describeWave,
  parsePhase,
  parseRatio,
  PHASE_OPTIONS,
  RATIO_OPTIONS,
  ratioLabel,
  type Phase,
  type Ratio,
  type WaveKey,
} from '@/lib/wave-model'
import visualAssets from '../../../config/visual-assets.json'

const volumes = [
  { title: '第一卷', focus: '代数、函数与波', lessons: 30, note: '从符号、方程与矢量，走到振动和叠加。' },
  { title: '第二卷', focus: '微积分与变化', lessons: 28, note: '把极限、导数、积分与微分方程逐字算清。' },
  { title: '第三卷', focus: '分析力学', lessons: 19, note: '从路径与对称性，理解守恒量和相空间。' },
  { title: '第四卷', focus: '数学物理工具', lessons: 23, note: '用复变、变换与偏微分方程解开场。' },
  { title: '第五卷', focus: '狭义相对论', lessons: 23, note: '从两条地基重建时间、空间与四维运动。' },
  { title: '第六卷', focus: '电磁学', lessons: 23, note: '从电荷与场走到麦克斯韦方程和辐射。' },
  { title: '第七卷', focus: '引力与宇宙', lessons: 22, note: '把引力写成时空几何，直到黑洞与引力波。' },
  { title: '第八卷', focus: '场论与动力学时空', lessons: 10, note: '从拉格朗日密度走向场方程与宇宙学。' },
]

function useActualTti(ready: boolean) {
  const pageRef = useRef(Taro.getCurrentInstance().page)
  const sentRef = useRef(false)
  const [shown, setShown] = useState(false)

  useDidShow(() => {
    sentRef.current = false
    setShown(true)
  })
  useDidHide(() => setShown(false))
  useUnload(() => {
    pageRef.current = null
  })

  useEffect(() => {
    const page = pageRef.current
    if (!shown || !ready || sentRef.current || typeof page?.setData !== 'function') return
    try {
      page.setData({ __lynx_timing_actual_tti: { stage: 'content_ready' } })
      sentRef.current = true
    } catch {
      // 观测能力异常不能阻断实验操作。
    }
  }, [shown, ready])
}

export default function Index() {
  const [phase, setPhase] = useState<Phase>(0)
  const [ratio, setRatio] = useState<Ratio>(1)
  const [horizonFailed, setHorizonFailed] = useState(false)
  const [horizonSettled, setHorizonSettled] = useState(false)
  const [waveFailed, setWaveFailed] = useState(false)
  const [waveSettled, setWaveSettled] = useState(false)

  const restoreExperiment = useCallback((phaseValue: unknown, ratioValue: unknown) => {
    setPhase(parsePhase(phaseValue))
    setRatio(parseRatio(ratioValue))
    setWaveFailed(false)
    setWaveSettled(false)
  }, [])

  useLoad((query) => {
    restoreExperiment(query.phase, query.ratio)
  })

  const result = describeWave(phase, ratio)
  const waveKey = `${phase}-${ratio}` as WaveKey
  const conditionText = `相位差 ${phase}° · 第二列振幅 ${ratioLabel(ratio)}`
  const amplitudeFormula = `|Y| = A√(1 + ${ratio}² + 2 × ${ratio} × cos${phase}°)`
  useActualTti(horizonSettled && waveSettled)

  const updateExperiment = (nextPhase: Phase, nextRatio: Ratio) => {
    if (nextPhase === phase && nextRatio === ratio) return
    setPhase(nextPhase)
    setRatio(nextRatio)
    setWaveFailed(false)
    setWaveSettled(false)
  }

  return (
    <View className="flex min-h-screen flex-col bg-[#05090F] text-[#F7F0E3]">
      <CustomNavSpace />

      <View className="px-6 pb-5 pt-2">
        <Text className="block text-xs font-medium tracking-widest text-[#D6A756]">LANDAU · 数理阅读</Text>
        <Text className="mt-3 block font-serif text-5xl font-semibold leading-tight tracking-wide text-[#F7F0E3]">数理炼气篇</Text>
        <Text className="mt-2 block text-xl leading-8 text-[#E8E1D6]">从一个负号，到弯曲的时空。</Text>
        <Text className="mt-4 block text-xs leading-5 text-[#78C7D4]">公众数理阅读 · 免费免登录 · 本地实验</Text>
      </View>

      <View className="px-4">
        <View className="aspect-[21/9] w-full overflow-hidden rounded-xl border border-[#5B472A] bg-[#0C131D]">
          {horizonFailed ? (
            <View className="flex h-full w-full items-center justify-center px-6">
              <Text className="text-center text-sm leading-6 text-[#D6A756]">黑洞场景暂未载入，实验仍可继续</Text>
            </View>
          ) : (
            <Image
              src={visualAssets.horizon}
              mode="aspectFill"
              className="h-full w-full"
              ariaLabel="深空中的黑洞、金色吸积盘与事件视界"
              onLoad={() => setHorizonSettled(true)}
              onError={() => {
                setHorizonFailed(true)
                setHorizonSettled(true)
                console.error('[landing] horizon image failed')
              }}
            />
          )}
        </View>
        <Text className="mt-2 block text-xs leading-5 text-[#A9A296]">事件视界是时空的因果边界，不是黑色星球的表面。</Text>
      </View>

      <View className="mx-4 mt-5 rounded-xl border border-[#5B472A] bg-[#0C131D] p-5">
        <View className="flex flex-row items-end justify-between gap-4">
          <View className="flex-1">
            <Text className="block text-xs font-medium tracking-widest text-[#D6A756]">实验 01 · 波的叠加</Text>
            <Text className="mt-2 block text-2xl font-semibold leading-8 text-[#F7F0E3]">让两列波相遇</Text>
          </View>
          <Text className="shrink-0 text-xs leading-5 text-[#78C7D4]">同频 · 同向</Text>
        </View>
        <Text className="mt-3 block text-sm leading-6 text-[#C8C1B6]">只改两个条件：相位差与第二列振幅。图像、公式和读数始终来自同一状态。</Text>
        <Text className="mt-4 block text-sm font-medium leading-6 text-[#78C7D4]">{conditionText}</Text>

        <View className="mt-3 aspect-[8/5] w-full overflow-hidden rounded-lg border border-[#26313A] bg-[#080E16]">
          {waveFailed ? (
            <View className="flex h-full w-full flex-col items-center justify-center px-6">
              <Text className="text-center text-sm leading-6 text-[#F2C14E]">波形图暂未载入</Text>
              <Text className="mt-1 text-center text-xs leading-5 text-[#A9A296]">读数仍由同一模型计算，可切换条件重试</Text>
            </View>
          ) : (
            <Image
              src={visualAssets.waves[waveKey]}
              mode="aspectFit"
              className="h-full w-full"
              ariaLabel={`${conditionText}的两列输入波与合成波`}
              onLoad={() => setWaveSettled(true)}
              onError={() => {
                setWaveFailed(true)
                setWaveSettled(true)
                console.error('[landing] wave image failed', { phase, ratio })
              }}
            />
          )}
        </View>

        <View className="mt-3 flex flex-row flex-wrap items-center gap-x-4 gap-y-2">
          <Text className="text-xs leading-5 text-[#D6A756]">细金线 · 第一列 y1</Text>
          <Text className="text-xs leading-5 text-[#78C7D4]">冷青线 · 第二列 y2</Text>
          <Text className="text-xs leading-5 text-[#FFE0A3]">粗金线 · 合成波</Text>
        </View>

        <View className="mt-5 border-t border-[#26313A] pt-4">
          <Text className="block text-xs leading-5 text-[#A9A296]">当前合成振幅</Text>
          <View className="mt-1 flex flex-row items-end justify-between gap-4">
            <Text className="font-mono text-5xl font-semibold leading-tight text-[#FFE0A3]">{result.amplitudeText}</Text>
            <Text className="flex-1 pb-1 text-right text-sm leading-6 text-[#E8E1D6]">{result.conclusion}</Text>
          </View>
          <Text className="mt-3 block font-mono text-xs leading-5 text-[#C8C1B6]">{amplitudeFormula}</Text>
          <Text className="mt-2 block text-sm leading-6 text-[#C8C1B6]">{result.explanation}</Text>
        </View>

        <View className="mt-5">
          <Text className="block text-sm font-medium leading-6 text-[#F7F0E3]">选择相位差</Text>
          <View className="mt-2 flex flex-row gap-2">
            {PHASE_OPTIONS.map((option) => (
              <Button
                key={option}
                variant="ghost"
                ariaLabel={`将相位差设为 ${option}°`}
                className={`h-11 flex-1 rounded-lg border px-2 text-sm font-medium ${phase === option ? 'border-[#D6A756] bg-[#2B2418] text-[#FFE0A3]' : 'border-[#26313A] bg-[#0B131D] text-[#E8E1D6]'}`}
                onClick={() => updateExperiment(option, ratio)}
              >
                {`${option}°`}
              </Button>
            ))}
          </View>
        </View>

        <View className="mt-4">
          <Text className="block text-sm font-medium leading-6 text-[#F7F0E3]">选择第二列振幅</Text>
          <View className="mt-2 flex flex-row gap-2">
            {RATIO_OPTIONS.map((option) => (
              <Button
                key={option}
                variant="ghost"
                ariaLabel={`将第二列振幅设为 ${ratioLabel(option)}`}
                className={`h-11 flex-1 rounded-lg border px-2 text-sm font-medium ${ratio === option ? 'border-[#D6A756] bg-[#2B2418] text-[#FFE0A3]' : 'border-[#26313A] bg-[#0B131D] text-[#E8E1D6]'}`}
                onClick={() => updateExperiment(phase, option)}
              >
                {option === 1 ? 'A · 等幅' : 'A/2 · 减半'}
              </Button>
            ))}
          </View>
        </View>

        <Button
          variant="outline"
          className="mt-5 h-11 w-full rounded-lg border-[#5B472A] bg-transparent text-sm text-[#FFE0A3]"
          onClick={() => updateExperiment(0, 1)}
        >
          复位到同相等幅
        </Button>
      </View>

      <View className="px-6 pb-8 pt-8">
        <Text className="block text-xs font-medium tracking-widest text-[#D6A756]">独立核对</Text>
        <Text className="mt-3 block text-2xl font-semibold leading-8">先预测，再看证据</Text>
        <View className="mt-5 border-l-2 border-[#D6A756] pl-4">
          <Text className="block text-sm font-medium leading-6 text-[#F7F0E3]">一 · 制造完全相消</Text>
          <Text className="mt-1 block text-sm leading-6 text-[#C8C1B6]">选择 180° 与等幅 A。核对两条输入波是否关于零轴镜像，以及合成读数为何为 0。</Text>
        </View>
        <View className="mt-5 border-l-2 border-[#78C7D4] pl-4">
          <Text className="block text-sm font-medium leading-6 text-[#F7F0E3]">二 · 只让第二列减半</Text>
          <Text className="mt-1 block text-sm leading-6 text-[#C8C1B6]">保持 180°，改选 A/2。解释为何还会剩余 0.50A，而不是继续全程相消。</Text>
        </View>
        <View className="mt-5 border-l-2 border-[#5B472A] pl-4">
          <Text className="block text-sm font-medium leading-6 text-[#F7F0E3]">三 · 换一个相位复算</Text>
          <Text className="mt-1 block text-sm leading-6 text-[#C8C1B6]">选择 90° 与等幅 A。用 √2A 复算 1.41A，再观察峰的位置是否也改变。</Text>
        </View>
      </View>

      <View className="mx-4 border-t border-[#26313A] px-2 py-8">
        <Text className="block text-xs font-medium tracking-widest text-[#D6A756]">模型边界</Text>
        <Text className="mt-3 block text-xl font-semibold leading-8">相消不是“波消失了”</Text>
        <Text className="mt-3 block text-sm leading-7 text-[#C8C1B6]">这里采用线性叠加：y1 = A sinθ，y2 = rA sin(θ + φ)。两列波频率相同、传播方向相同、相位差固定，A 为正的振幅尺度，φ 为相位差。</Text>
        <Text className="mt-3 block text-sm leading-7 text-[#C8C1B6]">全程相消要求 r = 1 且 φ = 180°（可再加整周）。若振幅不等，反相只能减弱，不能让每个位置的合位移都为零。</Text>
        <Text className="mt-3 block text-sm leading-7 text-[#C8C1B6]">这不是反向传播形成的驻波，也不讨论介质饱和等非线性效应。图中位移为归一化读数，不是某个具体介质的测量记录。</Text>
        <Text className="mt-4 block text-xs leading-5 text-[#A9A296]">本页是 L0-15 的互动导学，只覆盖同频叠加的一个目标，不代替完整课堂，也不把操作记为学完。</Text>
      </View>

      <View className="px-6 pb-10 pt-4">
        <Text className="block text-xs font-medium tracking-widest text-[#D6A756]">八卷 · 178 节</Text>
        <Text className="mt-3 block text-3xl font-semibold leading-10">沿着问题继续读</Text>
        <Text className="mt-2 block text-sm leading-6 text-[#A9A296]">每卷从自己的科学问题出发。课数来自 V5 教材目录。</Text>
        <View className="mt-5">
          {volumes.map((volume, index) => (
            <View key={volume.title} className={`flex flex-row gap-4 border-t border-[#26313A] py-5 ${index === volumes.length - 1 ? 'border-b' : ''}`}>
              <Text className="w-12 shrink-0 font-mono text-sm leading-6 text-[#D6A756]">{String(index + 1).padStart(2, '0')}</Text>
              <View className="flex-1">
                <View className="flex flex-row flex-wrap items-baseline justify-between gap-2">
                  <Text className="text-base font-semibold leading-6 text-[#F7F0E3]">{`${volume.title} · ${volume.focus}`}</Text>
                  <Text className="shrink-0 font-mono text-xs leading-5 text-[#78C7D4]">{`${volume.lessons} 节`}</Text>
                </View>
                <Text className="mt-2 block text-sm leading-6 text-[#A9A296]">{volume.note}</Text>
              </View>
            </View>
          ))}
        </View>
      </View>

      <View className="mx-6 mb-10 border-t border-[#5B472A] pt-5">
        <Text className="block text-xs leading-6 text-[#A9A296]">数理炼气篇 · 公众数理阅读</Text>
        <Text className="mt-1 block text-xs leading-6 text-[#A9A296]">无需账号，不收集个人资料；当前页面只保留这次实验的临时状态。</Text>
      </View>
    </View>
  )
}
