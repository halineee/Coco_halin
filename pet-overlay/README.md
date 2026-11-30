# 코코 펫 — 다른 앱 위에서 노는 강아지 두 마리

갤럭시 화면 아래쪽(또는 위쪽)에 강아지 두 마리를 띄워 두는 안드로이드 앱입니다.

- 12가지 동작 중 무작위: 걷기, 뛰기, 앉기, 엎드리기, 밥 먹기, 물 마시기, 공놀이, 짖기, 꼬리 흔들기, 하품, 잠자기, 긁기
- 강아지 위를 눌러도 아래 앱이 눌림 (터치 통과)
- 불투명도 20–80% (Android 12+는 80%를 넘으면 터치 통과를 막음)
- 위치(아래/위), 크기, 가장자리 간격 조절 · 화면 꺼지면 애니메이션 정지

## 설치
`pet-overlay/` 아래 파일이 바뀌어 푸시되면 GitHub Actions가 APK를 빌드해
릴리스 `coco-pet-latest` 에 `coco-pet.apk` 로 올립니다. 휴대폰에서 받아 설치하세요
("출처를 알 수 없는 앱" 허용 필요).

## 강아지 그림 바꾸기
지금 캐릭터는 `art/1.gif`~`art/5.gif` (왼쪽 푸들 = dog1, 오른쪽 빠삐용 = dog2) 에서 잘라낸 것입니다.
```
python3 tools/extract_gifs.py art
```
어떤 GIF 프레임을 어느 동작에 쓸지는 `tools/extract_gifs.py` 의 `POODLE` / `PAPILLON` 표에서 정합니다.

기본 캐릭터는 `tools/make_sprites.py` 가 부위(귀·머리·몸·다리·꼬리)를 조립해 동작별 프레임을 만듭니다.
털 색은 파일 위쪽 `DOGS` 에서 바꾸고 `python3 tools/make_sprites.py` 를 실행하세요.

사진을 그대로 픽셀화하려면:
```
python3 tools/pixelate.py 사진.jpg app/src/main/assets/dogs/dog1/base.png --height 44
python3 tools/pixelate.py 사진2.jpg app/src/main/assets/dogs/dog2/base.png --height 44 --flip
```
- 스프라이트는 **오른쪽**을 보고 있어야 함 (왼쪽을 보면 `--flip`)
- 배경이 단색인 옆모습 전신 사진이 가장 잘 됨
- 동작별 직접 그린 프레임을 넣으려면 `dogs/dog1/walk_4.png` 처럼
  `<동작>_<프레임수>.png` 가로 스트립을 추가 (동작 이름은 `PetAction.java` 참고)
