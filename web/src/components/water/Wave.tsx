/**
 * Mép nước giữa hai mảng màu. `under` là màu mảng nằm dưới mép.
 * Đường sóng lặp lại đúng nửa chiều rộng nên trôi vòng không thấy chỗ nối.
 */
export default function Wave({ under, back, className = '' }: {
  under: string; back?: string; className?: string;
}) {
  const crest = 'M0 34C120 8 240 8 360 34S600 60 720 34S960 8 1080 34S1320 60 1440 34S1680 8 1800 34S2040 60 2160 34S2400 8 2520 34S2760 60 2880 34V81H0Z';
  return (
    <div className={'wave ' + className} aria-hidden="true">
      {back && <svg className="wave-back" viewBox="0 0 2880 80" preserveAspectRatio="none"><path fill={back} d={crest}/></svg>}
      <svg className="wave-front" viewBox="0 0 2880 80" preserveAspectRatio="none"><path fill={under} d={crest}/></svg>
    </div>
  );
}
