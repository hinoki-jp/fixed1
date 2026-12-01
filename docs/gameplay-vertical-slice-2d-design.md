# Gameplay Vertical Slice — 2D 5×5 Design Specification

**โครงการ:** Kotoba no Tsukaikata Lab / ことばの使い方ラボ  
**สถานะ:** Draft design specification สำหรับ Vertical Slice แรก  
**อ้างอิงหลักการ:** [Communication-Driven Gameplay](communication-driven-gameplay-principles.md)  
**ขอบเขตเอกสาร:** ออกแบบ Gameplay Loop ปัจจุบันเท่านั้น ยังไม่ใช่การอนุมัติ implementation หรือการเปลี่ยน architecture/schema/runtime

---

## 1. เป้าหมายของ Vertical Slice

พิสูจน์ว่าเกม 2D แบบ 8-bit บนกระดาน 5×5 สามารถทำให้ผู้เล่น:

1. อ่านและตีความสถานการณ์ภาษาญี่ปุ่น
2. เคลื่อนที่ตัวละครเพื่อเข้าถึงคำที่ทยอยเลื่อนเข้ามาทีละบล็อก
3. ตัดสินใจเลือกเก็บคำที่ช่วยสื่อสารและหลีกเลี่ยงคำที่ไม่เหมาะกับสถานการณ์
4. นำคำที่เก็บได้ไปสร้างประโยค โดยแยกการเก็บคำออกจากลำดับประโยค
5. เลือก Particle และกำหนดความสัมพันธ์กับคำที่ถูกต้อง
6. ทดลอง แก้ไข และส่งคำตอบ
7. ได้รับผลประเมิน Grammar, Naturalness, Context และ Meaning แยกกัน
8. ไปถึงผลลัพธ์ที่สื่อสารได้ตรงกับเจตนาและสถานการณ์

Vertical Slice ต้องพิสูจน์วงจรตั้งแต่ Encounter จนถึง Communication Outcome ไม่ใช่แค่พิสูจน์การเดินหรือการเก็บ Token

## 2. ขอบเขตปัจจุบันและอนาคต

### อยู่ในขอบเขตปัจจุบัน

- 2D
- ตัวละครและภาพแนว 8-bit / Pixel Art
- กระดานสี่เหลี่ยม 5×5 รวม 25 ช่อง
- World ขนาดเล็ก มีขอบเขตชัดเจน
- ตัวละครเดินบน Grid
- Word Token ปรากฏและทยอยเลื่อนเข้ามาทีละบล็อก
- ผู้เล่นเข้าถึงและเก็บ Word Token ผ่านการเคลื่อนที่
- มี Challenge pressure และ Recovery Path
- เชื่อมต่อกับ Construction Semantics ที่มีอยู่ โดยไม่เขียนกฎภาษาใหม่ใน Presentation Layer

### เป็นวิสัยทัศน์อนาคต ไม่อยู่ในขอบเขตการสร้าง/ทดสอบรอบนี้

- ขยาย World ไปสู่ขนาดประมาณ 15×15 ช่องเป็นขอบเขตเป้าหมายคร่าว ๆ โดยต้องไม่เกินขนาดที่ผู้เล่นเดินและควบคุมได้ไหว
- 3D และ Free Movement
- ความรู้สึกแบบ Open World
- เปลี่ยนฉากหรือธีม โดยใช้ขอบเขต/โครงสร้าง World หลักเดิมวนกลับมาใช้ ไม่จำเป็นต้องสร้างโลกไร้ขอบเขต

ห้ามเพิ่มงาน 15×15 หรือ 3D เข้ามาใน Acceptance Criteria ของ Vertical Slice ปัจจุบัน

## 3. Board และ World Model

- Board เป็น Grid 5 คอลัมน์ × 5 แถว
- แต่ละช่องเป็นตำแหน่งเดินได้หนึ่ง Cell
- ตัวละครมีตำแหน่ง Grid ที่ชัดเจน และเคลื่อนที่ตามกติกา Cell-to-Cell ใน Prototype แรก
- World และ Board เป็นพื้นที่ Gameplay ไม่ใช่แผนผังลำดับประโยค
- Word Token อาจมีตำแหน่งและเส้นทางการเคลื่อนที่บน Board แต่ตำแหน่งนั้นใช้กำหนดการเข้าถึงเท่านั้น
- การเก็บ Token ต้องบันทึก Acquisition Order แยกจาก Construction Order
- การขยายขนาด Grid ในอนาคตต้องไม่เปลี่ยน semantics ของการเก็บคำและการสร้างประโยค


### Player Movement Safety และ Token Spawn Gate

การตรวจความปลอดภัยของเส้นทางผู้เล่นต้องยึด Q27 ที่ยืนยันแล้ว:

- **World 5×5 ปัจจุบันใช้ B เป็นหลัก:** ผู้เล่นต้องมีเส้นทางหลบออกจากบริเวณใกล้เคียงที่ถูกจำกัดหรือถูกล้อม ไม่ใช่เพียงมีช่องให้เดินต่อได้ทันทีหนึ่งช่อง
- **C เป็นชั้นเสริมในอนาคต:** เมื่อ World ขยายใหญ่ขึ้น จึงเพิ่มการตรวจความเชื่อมต่อของ World ในภาพรวม โดย 15×15 เป็นแนวทางขยายในอนาคต ไม่ใช่เกณฑ์ผ่านของ Prototype ปัจจุบัน
- Player Movement Safety เป็น Gate ก่อนยอมรับตำแหน่ง Token Spawn หากตำแหน่งไม่ผ่าน Safety ให้ปฏิเสธตำแหน่งนั้นและรอ/ค้นหาตำแหน่งอื่นตามกติกา Spawn ที่กำหนดไว้ ไม่ฝืน Spawn ลงในตำแหน่งที่ทำให้ผู้เล่นติดกับ
- Safety Gate ยับยั้งได้เฉพาะตำแหน่ง Spawn ที่ไม่ปลอดภัย ไม่เปลี่ยนกติกาการเลือกทิศทางหรือกติกา Spawn อื่นโดยไม่มีเหตุผลและการอนุมัติ
- **Token ไม่ใช่ Obstacle:** ผู้เล่นเดินผ่าน Cell ที่มี Token ได้ และเก็บได้เมื่อเดินเข้า Cell เดียวกันเท่านั้น Token จึงต้องไม่ถูกนับเป็นกำแพงหรือสิ่งกีดขวางในการตรวจเส้นทาง
- ยังไม่มีการกำหนด Wall, Blocked Cell, Hazard หรือ Obstacle ประเภทใหม่ จึงห้ามเพิ่มสมมติฐานเหล่านี้เข้าไปใน Prototype โดยอัตโนมัติ

การตรวจ Safety ต้องอิงโครงสร้าง World จริงและไม่ผูกกับขนาด 5×5 แบบตายตัว

**มุมกล้องที่ยืนยันแล้ว:** Top-down — มอง Board จากด้านบนในลักษณะเกม RPG 8-bit เดินบนแผนที่ ให้เห็นตำแหน่ง Cell และเส้นทางของตัวละคร/Word Token ชัดเจน โดยไม่ใช้มุมมอง Isometric เป็นค่าเริ่มต้น

**การเคลื่อนที่ที่ยืนยันแล้ว:** ใช้ 4 ทิศเท่านั้น — ขึ้น ลง ซ้าย ขวา (North, South, East, West) ไม่มีการเดินแนวทแยงใน Prototype ปัจจุบัน เพื่อให้การควบคุมและการตรวจตำแหน่ง Cell เรียบง่ายและทดสอบได้ชัดเจน

**ยังไม่กำหนด:** ความเร็ว Animation และรายละเอียด Sprite Sheet ต้องกำหนดในรอบ Interaction/Presentation Design ก่อน implementation

## 4. Character

ตัวละครเป็น 2D Pixel Art แบบ 8-bit และต้องทำหน้าที่ใน Gameplay จริง

Animation State ขั้นต้นที่ควรรองรับ:

- Idle
- Walk — แยกทิศทางตามการเคลื่อนที่บนมุมมอง Top-down
- Collect / Interact
- Blocked / Turn (ถ้าจำเป็นต่อการสื่อสารการควบคุม)

ข้อกำหนด:

- การเคลื่อนที่ต้องสอดคล้องกับตำแหน่ง Cell
- ต้องไม่ทำให้ผู้เล่นสับสนว่าตัวละครอยู่ช่องใด
- Animation ต้องไม่ขัดขวางการอ่าน Token หรือการตัดสินใจทางภาษา
- การเดินไม่ควรทำให้การสร้างประโยคหรือข้อมูลที่เก็บไว้สูญหาย
- Character Presentation ไม่มีสิทธิ์ประเมินความถูกต้องทางภาษา

## 5. Word Token Flow

### 5.1 การปรากฏและการเลื่อนเข้ามา

- Word Token ปรากฏเป็นบล็อกคำ
- Token ทยอยเข้ามาทีละบล็อก ไม่แสดงเป็นรายการคำทั้งหมดพร้อมกันตั้งแต่ต้น
- แต่ละ Token มีข้อมูลคำและชนิด Token ที่มาจาก Encounter/Scenario configuration
- Token เคลื่อนตามเส้นทางหรือแนวที่กำหนดไว้บน Board เพื่อสร้างข้อจำกัดด้านเวลาและการเข้าถึง
- การเลื่อนของ Token ต้องไม่ทำให้ผู้เล่นเข้าใจว่าตำแหน่งของ Token เป็นตำแหน่งคำในประโยค

### 5.2 ประเภท Token

Scenario/Encounter อาจกำหนด Token เป็นประเภทต่อไปนี้ โดยประเภทเป็นข้อมูลของสถานการณ์ ไม่ใช่การตัดสินทางภาษาสากล:

- **Useful / Required:** มีประโยชน์หรือจำเป็นต่อเจตนาการสื่อสาร
- **Alternative:** เป็นอีกทางเลือกหนึ่งที่อาจใช้สื่อสารได้
- **Context-sensitive:** เหมาะหรือไม่เหมาะขึ้นกับสิ่งที่ผู้เล่นต้องการสื่อและสถานการณ์
- **Decoy:** ตัวเลือกที่ไม่ตอบสนองโจทย์หรือทำให้การสื่อสารเบี่ยงเบนใน Scenario นี้

ห้ามติดป้ายคำว่า “ผิดเสมอ” โดยไม่อิง Scenario และห้ามลงโทษผู้เล่นเพียงเพราะเก็บ Token ที่ยังไม่มีหลักฐานว่าผิด

### 5.3 Acquisition

- การเก็บ Token ต้องเกิดจากการกระทำใน World อย่างชัดเจน
- เมื่อเก็บแล้ว Token เข้าสู่ Inventory/Available Word Bank
- ต้องรักษาลำดับการเก็บและตัวตนของแต่ละ occurrence
- การเก็บ Token ซ้ำของคำเดียวกันต้องไม่ทำให้ occurrence identity หายไป
- ผู้เล่นต้องไม่ถูกบังคับให้วางคำตามลำดับที่เก็บ

**วิธีเก็บ Token ที่ยืนยันแล้ว:** ผู้เล่นต้องเดินทับ Cell ที่มี Word Token จึงจะเก็บ Token ได้ (Walk-over Collection) ไม่ต้องกดปุ่ม Interact และไม่เก็บจากช่องที่อยู่ติดกัน

**ยังไม่กำหนด:** ความเร็ว Token, จำนวน Token ต่อ Wave, และรูปแบบเส้นทางแน่นอน ต้องผ่าน Interaction Design โดยคำนึงถึงความอ่านง่ายและความยากที่ยุติธรรม

## 6. Challenge Pressure และ Recovery

แรงกดดันควรเกิดจากการตัดสินใจที่มีความหมาย:

- เลือกว่าจะไล่เก็บ Token ใดก่อน
- ประเมินว่า Token ใดสัมพันธ์กับสถานการณ์
- ตัดสินใจว่าจะเสี่ยงเดินไปเก็บ Token ที่อยู่ไกลหรือไม่
- จัดการเวลาหรือจังหวะที่ Token เคลื่อนเข้ามา
- ยอมปล่อย Token บางตัวเพื่อรักษาโอกาสเก็บ Token ที่สำคัญกว่า

แต่ต้องมี Recovery Path:

- Token สำคัญที่พลาดอาจกลับมาใน Wave ถัดไปหรือมีทางเลือกอื่นตาม Encounter Design
- การพลาด Token ไม่ทำให้ Session ติดทางตันโดยอัตโนมัติ
- ต้องไม่รีเซ็ต Construction โดยไม่มีเหตุผล
- ต้องแยกความผิดพลาดด้านการเคลื่อนที่ออกจากผลประเมินภาษา
- ความเร็วไม่ควรมีน้ำหนักเหนือความสามารถในการสื่อสาร

การลงโทษ/ทรัพยากร/Timer แบบละเอียดเป็นเรื่องที่ต้องออกแบบภายหลัง ไม่กำหนดตัวเลขในเอกสารนี้

## 7. Construction Workspace Integration

หลังเก็บ Token ผู้เล่นนำคำเข้าสู่พื้นที่สร้างประโยคแยกจาก Board

- Challenge แสดง Lexical Token และให้เลือก Particle แยกต่างหาก
- Guided แสดงคำพร้อม Particle ที่แนบกัน
- ทั้งสองโหมดใช้ Construction Semantics เดียวกัน
- ผู้เล่นสามารถเพิ่ม ลบ เรียงใหม่ และแก้ไข Particle ได้
- Acquisition Order ไม่กำหนด Construction Order
- การเก็บคำไม่ใช่การ Submit
- การตรวจความครบถ้วนของโครงสร้างไม่ใช่ Language Evaluation
- การ Submit เป็นการกระทำชัดเจนของผู้เล่น
- ห้าม Auto-correct หรือจัดประโยคแทนผู้เล่น

Presentation/Gameplay Layer ต้องใช้ Game Domain API ที่มีอยู่ ไม่สร้างกฎ Particle, Grammar หรือ Sentence Reconstruction ซ้ำอีกชุดหนึ่ง

## 8. Context และ Four-Dimension Evaluation

การจบ Vertical Slice ต้องแสดงให้เห็นว่าเกมไม่ได้วัดแค่การเก็บคำหรือการเรียงคำ

ผลประเมินต้องแยก:

- **Grammar:** โครงสร้างและการใช้ Particle
- **Naturalness:** ความเป็นธรรมชาติของภาษาญี่ปุ่น
- **Context:** ความเหมาะสมกับสถานการณ์ บทสนทนา ความต้องการของคู่สนทนา และเจตนาการสื่อสาร
- **Meaning:** ความหมายที่ประโยคสื่อเทียบกับความตั้งใจ

ต้องรองรับคำตอบที่สื่อสารได้หลายรูปแบบ ไม่ยึด Accepted Answer เพียงรูปเดียวเป็นความจริงทั้งหมด

รักษาหลักฐาน Hybrid Evaluation:

- Approved Evidence ใช้รองรับสถานะที่อนุมัติแล้ว
- คำตอบที่ยังไม่มีหลักฐานต้องเป็น UNVERIFIED
- UNVERIFIED ไม่ใช่ Wrong
- Gemini/External Model เป็น Optional Future Provider เท่านั้น และไม่ใช่ dependency ของ Vertical Slice ปัจจุบัน

## 9. Adaptive Hint

Adaptive Hint ไม่ใช่เงื่อนไขบังคับของ First Playable Prototype แต่เป็นความสามารถเสริมใน Vertical Slice รุ่นถัดไป

เมื่อออกแบบ ให้ใช้สัญญาณที่ตรวจสอบได้ เช่น การหยุดนิ่งเป็นเวลานานร่วมกับ Construction ที่ยังไม่สมบูรณ์ หรือรูปแบบการแก้ไขซ้ำ ๆ และต้องเลือก Hint จากเนื้อหาที่ Scenario อนุมัติแล้ว

- Challenge Hint ต้องไม่เปิดเผย Intent/Answer
- Guided Hint ให้รายละเอียดได้มากกว่า
- ห้ามอนุมานว่า Naturalness ผิดจากการหยุดนิ่ง
- ห้ามสรุป Context ผิดโดยไม่มีข้อมูลสถานการณ์และความตั้งใจเพียงพอ
- มี Cooldown และผู้เล่นปิด Hint ได้

## 10. Architectural Boundaries

- Game Presentation รับผิดชอบการแสดงผลและ Input
- Gameplay/Encounter รับผิดชอบ Grid Movement, Token Spawn/Movement, Acquisition, Timer และ Recovery
- Game Domain รับผิดชอบ Session, Construction, Particle semantics และ Reconstruction
- Language Evaluation รับผิดชอบหลักฐานและผลสี่มิติ
- Scenario/Encounter configuration เป็นแหล่งข้อมูลของ Token และกติกาเฉพาะสถานการณ์

ห้าม:

- แก้ Sentence Engine เพื่อรองรับ Presentation โดยไม่มีการอนุมัติ
- เปลี่ยน Scenario Schema v1 โดยอ้อม
- รวม Encounter Token กับ GiNZA Chunks
- ให้ UI/Presentation ตัดสิน Grammar หรือ Context
- ให้ Token coordinates กลายเป็น sentence positions
- เพิ่ม React/FastAPI/Phaser หรือเปลี่ยน Technology Stack โดยไม่มีการอนุมัติแยกต่างหาก
- ผูกระบบกับ Gemini/API ภายนอกในรอบนี้

## 11. First Playable Vertical Slice — Acceptance Criteria

ถือว่าผ่านเมื่อผู้เล่นสามารถเล่นวงจรจริงได้ตั้งแต่ต้นจนจบและตรวจได้ว่า:

1. เริ่มจาก Scenario/Encounter ที่มีบริบทชัดเจน
2. เห็นตัวละคร 8-bit บน Board 5×5
3. ควบคุมตัวละครเดินระหว่าง Cell ได้อย่างเข้าใจง่าย โดยเคลื่อนที่ได้เฉพาะ 4 ทิศ (ขึ้น ลง ซ้าย ขวา) และไม่มีการเดินแนวทแยง
4. Word Token ทยอยเลื่อนเข้ามาทีละบล็อก
5. ผู้เล่นเลือกเดินไปเก็บ Token ได้ และ Token ที่เก็บปรากฏใน Inventory
6. มีการตัดสินใจจริงระหว่าง Token ที่มีประโยชน์ ทางเลือก และตัวลวงตาม Scenario
7. การเก็บคำไม่กำหนดลำดับการสร้างประโยค
8. การพลาด Token ไม่ทำให้ติดทางตันโดยไม่มี Recovery Path
9. ผู้เล่นสร้างและแก้ไขประโยคใน Construction Workspace ได้
10. Challenge แยก Particle และ Guided ใช้ Attached Token โดยมีความหมายเทียบกันได้
11. ผู้เล่น Submit เอง และเห็นผล Grammar, Naturalness, Context, Meaning แยกกัน
12. Context ประเมินความเหมาะสมต่อสถานการณ์และเจตนาการสื่อสาร ไม่ใช่แค่เทียบประโยคเฉลย
13. UNVERIFIED ไม่ถูกแสดงเป็นคำตอบผิด
14. Communication Outcome ไม่เท่ากับ Construction Complete
15. ความเร็ว/การเก็บ Token ไม่กลบคุณภาพการสื่อสาร

การทดสอบต้องเป็นการเล่นจริงแบบ End-to-End อย่างน้อยหนึ่ง Scenario ที่ผ่านการเตรียมข้อมูลและ Review แล้ว ไม่ใช่การทดสอบเฉพาะปุ่มหรือการเดินอย่างเดียว


### ระดับการทดสอบ

ผลการทดสอบต้องแยกเป็นสามระดับ:

1. **Unit Tests:** ตรวจตรรกะย่อยของ World, Movement, Player Movement Safety และการตรวจตำแหน่ง Spawn
2. **Integration Tests:** ตรวจการทำงานร่วมกันของ World, Safety Gate, Token Spawn/Movement/Acquisition และส่วนที่เชื่อมต่อกันใน Phase นั้น
3. **Gameplay Tests:** ตรวจการเล่นจริงและประสบการณ์ผู้เล่น รวมถึงการเคลื่อนที่ การเก็บ Token, Recovery, Construction และการสื่อสาร

การผ่าน Unit Tests หรือ Workflow ที่ทดสอบเฉพาะ World Core ไม่ถือเป็นหลักฐานว่า Integration หรือ Gameplay ผ่านแล้ว ต้องสรุปผลแต่ละระดับแยกกัน

## 12. Open Design Decisions ก่อน Implementation

เรื่องต่อไปนี้ยังต้องตัดสินใจใน Interaction/Presentation Design และห้ามสมมติแทนผู้ใช้:

1. Token เคลื่อนเข้ามาจากขอบด้านใดบ้างและใช้เส้นทางแบบใด
2. Token เคลื่อนทีละ Cell หรือมีการเลื่อนแบบต่อเนื่องระหว่าง Cell
3. จำนวน Token ต่อ Wave และช่วงเวลาระหว่าง Token
4. Timer, Resource และบทลงโทษที่เหมาะสม
5. รูปแบบการแสดง Inventory และ Construction Workspace ในหน้าจอเดียวกันหรือแยกส่วน

การตัดสินใจเหล่านี้ต้องประเมินทั้งความเข้าใจง่าย ความยุติธรรมของ Challenge และผลต่อการตัดสินใจทางภาษา

## 13. ลำดับการทำงาน

1. ปิดการออกแบบ Interaction/Presentation Decisions ที่ยังเปิดอยู่ โดยยึด Board 5×5, 2D/8-bit, มุมมอง Top-down และการเคลื่อนที่ 4 ทิศเป็นข้อกำหนดที่ยืนยันแล้ว
2. ตรวจ B1 Developer-owned Challenge Secrecy Gate แยกต่างหากก่อนประกาศความพร้อม
3. ทำ First Playable Prototype แยกจาก Streamlit Test Lab หลังได้รับอนุมัติ implementation
4. เชื่อม Game Domain เดิมโดยไม่เปลี่ยน contracts ที่ได้รับการยืนยัน
5. เพิ่ม Evaluation และ Communication Outcome integration
6. เพิ่ม Adaptive Hint เมื่อ Core Loop มีความเสถียร
7. ทำ End-to-End Experience Test

เอกสารนี้เป็นแบบออกแบบ ไม่อนุมัติการ merge PR, B2/B3, UAT, C3, การเปลี่ยน Stack, schema หรือ implementation โดยอัตโนมัติ
