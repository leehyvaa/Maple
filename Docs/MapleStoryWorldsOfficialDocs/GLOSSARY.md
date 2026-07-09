# 핵심 용어

> 아래 설명은 탐색용 요약입니다. 정확한 정의는 연결된 공식 문서 요약과 원문을 확인하세요.

- **World**: 크리에이터가 제작·출시하는 전체 게임 단위. 맵, UI, 공통 엔티티와 설정을 포함합니다.
- **Map**: World 안의 플레이 공간 단위. 시작 맵, 출시 포함 여부, 포탈 이동 등을 별도로 관리합니다.
- **Entity**: 월드에 놓이는 객체 단위. 기능은 Component의 조합으로 구성합니다. [관련 문서](docs/01-basic/p54.md)
- **Component**: Entity에 추가하는 기능 단위. 프로퍼티와 함수를 가지며 정확한 실행 공간을 확인해야 합니다. [관련 문서](docs/01-basic/p54.md)
- **Property**: Component·스크립트가 보유하는 상태 값. 동기화 범위와 실행 공간이 네트워크 비용·보안에 영향을 줍니다. [관련 문서](docs/01-basic/p205.md)
- **Model**: 반복 배치하거나 재사용할 Entity 구성을 묶은 자산입니다. [관련 문서](docs/01-basic/p55.md)
- **Service**: 특정 시스템 기능을 제공하는 전역 접근 API 계열입니다. 예: `_UserService`, `_DataStorageService`, `_InputService`.
- **Logic**: 월드 전반에서 사용하는 논리 기능/API 계열입니다. 예: `_UtilLogic`, `_TweenLogic`.
- **Event**: 상태 변화나 사용자 입력 등을 전달하는 통지 단위. 핸들러의 실행 공간과 발신 주체를 함께 확인합니다.
- **Server / Client**: 서버는 권한 있는 게임 상태와 영속 데이터를 처리하고, 클라이언트는 입력·UI·로컬 연출을 주로 담당합니다. [실행 제어](docs/01-basic/p210.md)
- **동기화**: 서버와 클라이언트 사이에서 Property·Event·Entity 상태를 전달하는 과정. 필요 범위만 전송하도록 설계합니다. [프로퍼티 동기화](docs/01-basic/p208.md)
- **World Instance**: 동일 World의 실행 공간을 여러 인스턴스로 분리하는 개념. 인스턴스 사이 통신과 데이터 범위를 구분합니다. [관련 문서](docs/01-basic/p984.md)
- **DataStorage**: 영속 데이터를 저장하는 API군. Global, User, Creator, Sortable 종류마다 값 타입과 범위가 다릅니다. [활용 가이드](docs/01-basic/p692.md)
- **RUID**: 공식 리소스를 식별하는 값. 로컬 파일 경로처럼 취급하지 말고 공식 리소스 선택·사용 흐름을 따릅니다.
- **postId**: 공식 Docs 페이지의 안정 식별자. 이 지식베이스도 파일명과 manifest 키로 postId를 사용합니다.
