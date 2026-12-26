그림 변환기
그림을 다시 변환할 때만 필요합니다. 모드를 빌드하는 데에는 baked 폴더만 있으면 됩니다.

[준비]
Python 3.13에서 확인했습니다.
pip install numpy scipy opencv-python Pillow bpy meshoptimizer etcpak archspec astc-encoder-py manifold3d embreex moderngl
  bpy: 안에 든 mathutils의 삼각분할을 씁니다.   meshoptimizer 0.2.30a0, etcpak 0.9.15, astc-encoder-py 0.1.12에서 확인했습니다.
  manifold3d: 부품을 더하고 빼는 입체 연산.   embreex: 구석 그늘을 굽는 빛줄기 계산.
  moderngl: 미리보기와 확인용 그림을 그릴 때 필요합니다.
C 컴파일러(gcc 또는 clang): asm/poly.c를 처음 실행할 때 자동으로 컴파일합니다. Linux에서만 확인했고 Windows에서는 시험하지 못했습니다.
Windows에서는 먼저 set PYTHONUTF8=1 을 실행합니다. 글 파일이 모두 UTF-8입니다.
dump 폴더: regions.tsv, blocks.tsv, page0.png ~ page3.png
  게임이 메모리에 올린 스프라이트 묶음을 내보낸 것입니다. 용량 때문에 넣지 않았습니다.

[순서]  모두 converter 폴더에서 실행합니다.
 1. every.py             건물(names.json)과 유닛, 아이템(units.json)의 기본 메시 -> cache/     (유닛 쪽만: every.py --units)
 2. walls.py             지형 벽 -> cachew/
 3. boulders.py          바위(boulders.json) -> cachew/
 4. props.py             나무, 덤불, 결정, 궤도, 이어 붙이는 화면 -> cachep/
 5. solid_all.py         건물의 이전 방식 몸통 -> cache/     공장 뼈대의 높이를 6번이 여기서 읽으므로 끝나면 cache를 cache_old로 복사해 둡니다
 6. asm/batch.py         건물 그림 300개를 부품 조립 방식으로 다시 만들어 cache/와 cachel/을 바꾸고 확인용 그림을 preview/img에 쓴다     (일부만: asm/batch.py 이름정규식)
 7. heads.py bake        포탑 머리 -> cache/, head.txt, assets/tops.txt의 "# heads" 아래 줄
 8. asm/export.py        이름표(asm.txt 등)와 창 높이(assets/window.txt)를 쓴다     인자 없이 실행
 9. pack.py              모두 묶는다 -> fineout/
10. lods.py, lodpatch.py 먼 거리와 그림자에 쓰는 단순한 메시 -> fineout/lod.bin     9번을 다시 돌리면 10번도 반드시 다시 돌릴 것(그림자가 어긋난다)
11. squeeze.py           PC용 그림을 BC7로 압축 -> fineout/*.bc7
12. pocket.py            휴대폰용 그림을 ASTC로 압축 -> fineout/*.astc
 -  bake_all.py          이전 방식 변환기. 정밀 메시가 없는 작은 그림용 -> relief.bin
13. seal.py              fine.bin, lod.bin, relief.bin의 모델을 하나에 눌러 담는다 -> fineout/models.bin
끝나면 fineout의 models.bin, *.bc7, *.astc를 baked 폴더로 옮깁니다.

[부품 조립: asm 폴더]
kit.py        원본 그림을 색마다 떼어 낸다. 떨어져 있는 조각도 따로 센다. 짝이 되는 조각은 네 방향·거울 다수결로 모양을 맞춘다
outline.py    조각의 계단진 픽셀 윤곽을 곧은 변으로 바꾼다
forge.py      입체 연산(기둥, 비탈, 합치고 빼기)과 모서리 깎기
auto.py       조립법이 따로 없는 건물: 그려진 명암으로 비탈과 평면을 나누고 부품을 만들어 조립한다
recipes.py, layered.py, hand_0~3.py, hand_9.py     건물마다 손으로 적은 조립법. 뒤의 것이 앞의 것을 대신한다
              이름 뒤의 @g는 화물이 드나드는 문이 열린 모양, @r은 몸통과 따로 움직이는 고리(hand_3.py). 금속 정도가 1인 재료는 네온관이다
side.py       옆면의 벽 네 가지와 부속 모음         plans.py     건물마다 어떤 벽과 부속을 쓰는지
dress.py      안 보이는 면을 버리고, 구석 그늘과 덧그림이 닿는 자리를 굽는다
export.py     게임 자료와 먼 거리 메시로 내보낸다     look.py      게임과 같은 계산식으로 그리는 미리보기

[사람이 정한 값]  원본 그림에는 높이와 옆면이 없습니다. 그림에서 읽을 수 없어 정한 값은 아래 파일에 모아 두었습니다.
asm/plans.py                 옆면의 벽 방식과 부속(전부 새로 정한 것). docs/side-walls.md에 표로도 있습니다
asm의 조립법들               층마다의 높이, 비탈의 끝, 우물의 깊이
peak03.txt                   확정된 건물 높이. 모든 건물의 전체 높이는 이 값에 맞춘다
spec.json, spec_R1~R3.json   이전 방식에서 어느 면이 어느 층인지. note에 그렇게 읽은 까닭을 적었다
mean03.json                  every.py가 처음 만든 메시의 평균 높이
frames.json                  공장 뼈대가 가운데에서 솟는 높이
heads.json                   포탑 부품의 밑면과 윗면(blocks), base는 받침 높이에 곱하는 값, cap은 머리에 가려지는 받침 꼭지를 자르는 높이
assets/tops.txt              얹히는 부품의 윗면 높이
facts.json                   게임 코드에서 뽑은 블록 종류와 쓰는 그림 이름

[미리보기]
asm/batch.py 이름정규식      고른 모델만 다시 만들고 원본, 여러 방향의 모습을 preview/img에 쓴다
sv.py, rv.py, cu.py          이전 방식의 미리보기
